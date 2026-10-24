from __future__ import annotations

from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from playwright.sync_api import sync_playwright

from .model import Observation, build_observation


def _text(page, selector: str | None) -> str | None:
    if not selector:
        return None
    element = page.locator(selector).first
    return element.inner_text().strip() if element.count() else None


def _options(page, control: dict) -> list[tuple[str, str]]:
    selector = control["selector"]
    if control["kind"] == "select":
        return page.locator(f"{selector} option").evaluate_all("els => els.filter(e => !e.disabled && e.value).map(e => [e.value, e.textContent.trim()])")
    if control["kind"] == "radio":
        return page.locator(selector).evaluate_all("els => els.filter(e => !e.disabled).map(e => [e.value, (e.closest('label')?.textContent || e.getAttribute('aria-label') || e.value).trim()])")
    if control["kind"] == "button":
        return page.locator(selector).evaluate_all("els => els.map((e,i) => [String(i), (e.getAttribute('aria-label') || e.title || e.textContent).trim()]).filter((_,i) => !els[i].disabled)")
    raise ValueError(f"Unsupported control kind: {control['kind']}")


def _chrome_path() -> str | None:
    for path in (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"), Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")):
        if path.exists():
            return str(path)
    return None


def _verify_robots(url: str) -> None:
    if url.startswith("file://"):
        return
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        with urlopen(Request(robots_url, headers={"User-Agent": "Vyntrava-Enki/1.0"}), timeout=15) as response:
            if not response.headers.get("Content-Type", "").startswith("text/plain"):
                raise RuntimeError("robots.txt content type unverified")
            rules = RobotFileParser()
            rules.parse(response.read(100_000).decode("utf-8", errors="replace").splitlines())
            if not rules.can_fetch("Vyntrava-Enki", url):
                raise PermissionError("robots.txt disallows this page")
    except HTTPError as exc:
        if exc.code != 404:
            raise RuntimeError(f"robots.txt HTTP {exc.code}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"robots.txt unavailable: {type(exc).__name__}") from exc


def _combinations(page, controls: list[dict], index: int = 0, variant: dict[str, str] | None = None):
    variant = variant or {}
    if index == len(controls):
        yield variant.copy()
        return
    control = controls[index]
    choices = _options(page, control)
    if "include" in control:
        choices = [(value, label) for value, label in choices if value in control["include"] or label in control["include"]]
    for value, label in choices:
        if control["kind"] == "select":
            page.locator(control["selector"]).select_option(value, force=True)
        elif control["kind"] == "button":
            page.locator(control["selector"]).nth(int(value)).click()
        else:
            page.locator(f'{control["selector"]}[value="{value}"]').check()
        page.wait_for_timeout(100)
        yield from _combinations(page, controls, index + 1, {**variant, control["name"]: label})


def _extract_matrix(page, config: dict, quantities: list[int]) -> list[Observation]:
    rows = page.locator(config["row_selector"])
    rows.first.wait_for()
    result = []
    for index in range(rows.count()):
        row = rows.nth(index)
        name = row.locator(config["row_name_selector"]).inner_text().strip()
        stock_selector = config.get("row_stock_selector")
        stock = row.locator(stock_selector).inner_text().strip() if stock_selector and row.locator(stock_selector).count() else None
        field = row.locator(config["row_quantity_selector"])
        max_value = field.get_attribute("max")
        for quantity in quantities:
            if max_value and quantity > int(max_value):
                continue
            field.fill(str(quantity))
            field.dispatch_event("input")
            field.dispatch_event("change")
            page.wait_for_timeout(config.get("settle_ms", 200))
            count_text = _text(page, config["summary_count_selector"]) or ""
            count_match = re.search(r"\d+", count_text)
            count_matches = count_match is not None and int(count_match.group()) == quantity
            product_name = _text(page, config["product_selector"]) or "UNKNOWN"
            product_id = _text(page, config.get("sku_selector")) or product_name
            result.append(build_observation(source=config["source"], product=product_name, product_id=product_id, variant={"displayed_combination": name}, quantity=quantity, currency=config.get("currency"), raw_unit=_text(page, config.get("unit_price_selector")), raw_total=_text(page, config["summary_total_selector"]), raw_stock=stock, url=page.url, raw_html=page.content(), stale=not count_matches))
        field.fill("0")
        field.dispatch_event("input")
        field.dispatch_event("change")
    return result


def extract_source(config: dict) -> list[Observation]:
    """Read a bounded product page; configuration is the allowlisted registry entry."""
    if not config.get("source") or not config.get("url"):
        raise ValueError("source and url are required")
    if not config["url"].startswith(("https://", "http://", "file:///")):
        raise ValueError("unsupported source URL")
    _verify_robots(config["url"])
    quantities = config.get("quantities", [1])
    if not quantities or any(not isinstance(q, int) or isinstance(q, bool) or q < 1 for q in quantities):
        raise ValueError("quantities must be positive integers")
    with sync_playwright() as playwright:
        kwargs = {"headless": True}
        chrome = _chrome_path()
        if chrome:
            kwargs["executable_path"] = chrome
        browser = playwright.chromium.launch(**kwargs)
        try:
            page = browser.new_page()
            response = page.goto(config["url"], wait_until="domcontentloaded", timeout=config.get("timeout_ms", 30000))
            if response and response.status >= 400:
                raise RuntimeError(f"HTTP {response.status}")
            page.wait_for_timeout(config.get("settle_ms", 200))
            page.set_default_timeout(config.get("action_timeout_ms", 5000))
            if config.get("adapter") == "matrix":
                return _extract_matrix(page, config, quantities)
            controls = config.get("variant_controls", [])
            result = []
            for variant in _combinations(page, controls):
                previous_total = None
                previous_quantity = None
                for quantity in quantities:
                    if config.get("quantity_selector"):
                        field = page.locator(config["quantity_selector"])
                        field.fill(str(quantity))
                        field.dispatch_event("change")
                        field.blur()
                    page.wait_for_timeout(config.get("settle_ms", 200))
                    raw_total = _text(page, config.get("total_price_selector"))
                    raw_unit = _text(page, config.get("unit_price_selector"))
                    raw_stock = _text(page, config.get("stock_selector"))
                    raw_html = page.content()
                    product_name = variant.get(config.get("product_variant_key", "")) or _text(page, config.get("product_selector")) or "UNKNOWN"
                    product_id = _text(page, config.get("sku_selector")) or product_name
                    result.append(build_observation(source=config["source"], product=product_name, product_id=product_id, variant=variant.copy(), quantity=quantity, currency=config.get("currency"), raw_unit=raw_unit, raw_total=raw_total, raw_stock=raw_stock, url=page.url, raw_html=raw_html, stale=previous_total is not None and previous_quantity != quantity and previous_total == raw_total))
                    previous_total, previous_quantity = raw_total, quantity
            return result
        finally:
            browser.close()
