import csv
import json
import sqlite3

from src.workana.model import build_observation
from src.workana.storage import History


def sample(total, stock="Disponible"):
    return build_observation(source="shop", product="Remera", product_id="R1", variant={"color": "Azul"}, quantity=5, currency="ARS", raw_unit=None, raw_total=f"$ {total}", raw_stock=stock, url="https://shop.test/r1", raw_html=f"<b>{total}</b>")


def test_repeated_identity_in_run_does_not_duplicate_and_preserves_raw(tmp_path):
    history = History(tmp_path / "history.sqlite", tmp_path / "evidence")
    history.start_run("run1")
    assert history.add("run1", sample(5000)) is True
    assert history.add("run1", sample(5000)) is False
    with sqlite3.connect(tmp_path / "history.sqlite") as db:
        assert db.execute("select count(*) from observations").fetchone()[0] == 1
    assert (tmp_path / "evidence" / f"{sample(5000).content_hash}.html").read_text(encoding="utf-8") == "<b>5000</b>"


def test_new_run_keeps_history_and_records_price_availability_changes(tmp_path):
    history = History(tmp_path / "history.sqlite", tmp_path / "evidence")
    history.start_run("run1")
    history.add("run1", sample(5000))
    history.start_run("run2")
    history.add("run2", sample(4500, "Sin stock"))
    with sqlite3.connect(tmp_path / "history.sqlite") as db:
        assert db.execute("select count(*) from observations").fetchone()[0] == 2
        changes = db.execute("select field, old_value, new_value from changes order by field").fetchall()
    assert changes == [("displayed_total", "5000.00", "4500.00"), ("stock", "AVAILABLE", "UNAVAILABLE"), ("unit_price", "1000.00", "900.00")]


def test_run_exports_same_observations_to_json_and_csv(tmp_path):
    history = History(tmp_path / "history.sqlite", tmp_path / "evidence")
    history.start_run("run1")
    history.add("run1", sample(5000))
    history.export("run1", tmp_path)
    rows = json.loads((tmp_path / "run1.json").read_text(encoding="utf-8"))
    with (tmp_path / "run1.csv").open(encoding="utf-8", newline="") as file:
        csv_rows = list(csv.DictReader(file))
    assert len(rows) == len(csv_rows) == 1
    assert rows[0]["displayed_total"] == csv_rows[0]["displayed_total"] == "5000.00"
    assert rows[0]["evidence"]["total_raw"] == "$ 5000"


def test_numeric_visible_stock_is_available_without_guessing_quantity():
    assert sample(5000, "40 disponibles").stock == "AVAILABLE"
    assert sample(5000, "próximamente").stock == "UNKNOWN"


def test_csv_preserves_indicative_amount_and_numeric_stock(tmp_path):
    item = build_observation(source="shop", product="Buzo", product_id="B1", variant={}, quantity=3, currency="ARS", raw_unit="Desde $ 49.900", raw_total="Desde $ 149.700", raw_stock="40 en stock", url="https://shop.test/b1", raw_html="<b>Buzo</b>")
    history = History(tmp_path / "history.sqlite", tmp_path / "evidence")
    history.start_run("run1")
    history.add("run1", item)
    history.export("run1", tmp_path)
    with (tmp_path / "run1.csv").open(encoding="utf-8-sig", newline="") as file:
        row = next(csv.DictReader(file))
    assert row["indicative_unit_price"] == "49900.00"
    assert row["indicative_total"] == "149700.00"
    assert row["stock_quantity"] == "40"


def test_indicative_prices_and_numeric_stock_are_preserved_without_confirmation():
    indicative = build_observation(source="ib", product="Remera", product_id="remera", variant={"size": "L"}, quantity=3, currency="ARS", raw_unit="Desde $29.900 c/u", raw_total="Desde $89.700", raw_stock=None, url="https://example.test", raw_html="<p>Desde $89.700</p>")
    assert indicative.status == "INDICATIVE"
    assert indicative.unit_price is None and indicative.displayed_total is None
    assert indicative.indicative_unit_price == "29900.00"
    assert indicative.indicative_total == "89700.00"
    stocked = build_observation(source="clv", product="Top", product_id="ART 7403", variant={"color": "Negro"}, quantity=3, currency="ARS", raw_unit="$13,000", raw_total="$39.000", raw_stock="· 42 en stock", url="https://example.test", raw_html="<p>42 en stock</p>")
    assert stocked.stock == "AVAILABLE"
    assert stocked.stock_quantity == 42
