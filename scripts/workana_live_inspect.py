"""Read-only access and DOM inspection for one public Workana candidate."""
from __future__ import annotations

import argparse
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from playwright.sync_api import sync_playwright


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--interact", action="store_true", help="Change local selectors only; never submit")
    args = parser.parse_args()
    origin = urlparse(args.url)
    robots_url = f"{origin.scheme}://{origin.netloc}/robots.txt"
    status = {"url": args.url, "robots_url": robots_url}
    try:
        with urlopen(Request(robots_url, headers={"User-Agent": "Vyntrava-Enki/1.0"}), timeout=15) as response:
            body = response.read(100_000).decode("utf-8", errors="replace")
            if not response.headers.get("Content-Type", "").startswith("text/plain"):
                status["access"] = "ROBOTS_UNVERIFIED"
                print(json.dumps(status))
                return 2
            rules = RobotFileParser()
            rules.parse(body.splitlines())
            if not rules.can_fetch("Vyntrava-Enki", args.url):
                status["access"] = "ROBOTS_DENIED"
                print(json.dumps(status))
                return 2
            status["access"] = "ROBOTS_ALLOWED"
    except HTTPError as exc:
        if exc.code != 404:
            status.update(access="ROBOTS_UNVERIFIED", error=f"HTTP {exc.code}")
            print(json.dumps(status))
            return 2
        status["access"] = "ROBOTS_NOT_FOUND"
    except (URLError, TimeoutError, OSError) as exc:
        status.update(access="ROBOTS_UNVERIFIED", error=type(exc).__name__)
        print(json.dumps(status))
        return 2
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe")
            try:
                page = browser.new_page()
                response = page.goto(args.url, wait_until="domcontentloaded", timeout=20000)
                status["http_status"] = response.status if response else None
                if response and response.status >= 400:
                    status["access"] = "HTTP_BLOCKED"
                else:
                    if args.interact and origin.netloc == "celavie.com.ar":
                        page.locator("#pa_color").select_option("chocolate", force=True)
                        page.locator("#pa_talle").select_option("medium", force=True)
                        page.wait_for_timeout(500)
                    if args.interact and origin.netloc == "www.identibasics.com":
                        page.locator(".variant-producto").first.select_option("buzo")
                        page.locator(".variant-talle").first.select_option("M")
                        quantity = page.locator('input[aria-label="Cantidad"]').first
                        quantity.fill("3")
                        quantity.dispatch_event("change")
                        page.wait_for_timeout(500)
                    status["title"] = page.title()
                    status["selects"] = page.locator("select").evaluate_all("els => els.map(e => ({name:e.name,id:e.id,options:[...e.options].map(o => ({value:o.value,label:o.textContent.trim()}))}))")
                    status["inputs"] = page.locator("input").evaluate_all("els => els.filter(e => ['number','radio'].includes(e.type)).map(e => ({type:e.type,name:e.name,id:e.id,value:e.value}))")
                    status["prices"] = page.locator(".price, [id*=price], [class*=total]").all_inner_texts()[:20]
                    status["select_context"] = page.locator("select").evaluate_all("els => els.slice(0,2).map(e => e.parentElement.outerHTML.slice(0,1200))")
                    status["quantity_context"] = page.locator('input[type="number"]').evaluate_all("els => els.slice(-1).map(e => e.parentElement.outerHTML.slice(0,1000))")
                    status["candidate_fields"] = page.locator(".product_title, .sku, .summary .price, .woocommerce-variation-price, .woocommerce-variation-availability, .stock, .quote-total, [class*=total]").evaluate_all("els => els.slice(0,16).map(e => ({selector:e.tagName.toLowerCase(),class:e.className,text:e.textContent.trim().slice(0,160)}))")
                    status["color_context"] = page.locator('[class*="color"]').evaluate_all("els => els.slice(0,8).map(e => e.outerHTML.slice(0,500))")
            finally:
                browser.close()
    except Exception as exc:
        status.update(access="BROWSER_ERROR", error=f"{type(exc).__name__}: {str(exc)[:300]}")
    print(json.dumps(status))
    return 0 if status["access"] in {"ROBOTS_ALLOWED", "ROBOTS_NOT_FOUND"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
