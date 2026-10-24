from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re


MONEY = re.compile(r"(?:\$|ARS\s*|USD\s*|US\$\s*)\s*([0-9][0-9.,]*)", re.I)


def parse_money(raw: str | None) -> Decimal | None:
    if not raw or any(word in raw.lower() for word in ("desde", "a partir", "aprox", "consultar")):
        return None
    matches = MONEY.findall(raw)
    if len(matches) != 1:
        return None
    value = matches[0]
    if "," in value and "." in value:
        value = value.replace(".", "").replace(",", ".") if value.rfind(",") > value.rfind(".") else value.replace(",", "")
    elif "," in value:
        value = value.replace(",", ".") if len(value.split(",")[-1]) <= 2 else value.replace(",", "")
    elif "." in value and len(value.split(".")[-1]) == 3:
        value = value.replace(".", "")
    try:
        amount = Decimal(value)
        return amount if amount > 0 else None
    except InvalidOperation:
        return None


@dataclass(frozen=True)
class Observation:
    source: str
    product: str
    product_id: str
    variant: dict[str, str]
    quantity: int
    currency: str | None
    unit_price: str | None
    displayed_total: str | None
    stock: str
    url: str
    observed_at: str
    status: str
    evidence: dict[str, str | None]
    content_hash: str
    raw_html: str
    indicative_unit_price: str | None = None
    indicative_total: str | None = None
    stock_quantity: int | None = None

    @property
    def identity(self) -> str:
        return json.dumps([self.source, self.product_id, self.variant, self.quantity], sort_keys=True, ensure_ascii=False)

    def public_dict(self) -> dict:
        data = asdict(self)
        data.pop("raw_html")
        return data


def build_observation(*, source: str, product: str, product_id: str, variant: dict[str, str], quantity: int, currency: str | None, raw_unit: str | None, raw_total: str | None, raw_stock: str | None, url: str, raw_html: str, observed_at: str | None = None, stale: bool = False) -> Observation:
    unit = parse_money(raw_unit)
    total = parse_money(raw_total)
    indicative = any("desde" in (v or "").lower() or "a partir" in (v or "").lower() for v in (raw_unit, raw_total))
    indicative_unit = parse_money(re.sub(r"\b(?:desde|a partir de)\b", "", raw_unit, flags=re.I)) if indicative and raw_unit else None
    indicative_total = parse_money(re.sub(r"\b(?:desde|a partir de)\b", "", raw_total, flags=re.I)) if indicative and raw_total else None
    if indicative:
        status = "INDICATIVE"
    elif stale:
        status = "STALE_PRICE"
    elif unit is None and total is None:
        status = "MISSING_PRICE"
    elif currency not in {"ARS", "USD"}:
        status = "MISSING_CURRENCY"
    elif unit is not None and total is not None and abs(unit * quantity - total) > Decimal("0.01"):
        status = "INCONSISTENT_PRICE"
    elif total is not None and unit is None:
        unit = total / quantity
        status = "EXACT"
    elif unit is not None and total is None:
        status = "UNIT_ONLY"
    else:
        status = "EXACT"
    if status not in {"EXACT", "UNIT_ONLY"}:
        unit = total = None
    stock_text = (raw_stock or "").strip().lower()
    stock_match = re.search(r"\b(\d+)\s+(?:en stock|disponibles)\b", stock_text)
    stock_quantity = int(stock_match.group(1)) if stock_match else None
    if stock_text in {"disponible", "en stock", "hay stock"} or stock_quantity is not None and stock_quantity > 0:
        stock = "AVAILABLE"
    elif stock_text in {"sin stock", "agotado", "no disponible"} or stock_quantity == 0:
        stock = "UNAVAILABLE"
    else:
        stock = "UNKNOWN"
    fmt = lambda value: format(value.quantize(Decimal("0.01")), "f") if value is not None else None
    return Observation(source, product, product_id, variant, quantity, currency, fmt(unit), fmt(total), stock, url, observed_at or datetime.now(timezone.utc).isoformat(), status, {"unit_raw": raw_unit, "total_raw": raw_total, "stock_raw": raw_stock}, hashlib.sha256(raw_html.encode("utf-8")).hexdigest(), raw_html, fmt(indicative_unit), fmt(indicative_total), stock_quantity)
