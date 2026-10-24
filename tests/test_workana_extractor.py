from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from src.workana.extractor import extract_source


FIXTURES = Path(__file__).parent / "fixtures"


def config(name, **extra):
    base = {
        "source": name,
        "url": (FIXTURES / f"workana_{name}.html").resolve().as_uri(),
        "product_selector": ".name",
        "sku_selector": ".sku",
        "quantity_selector": "#qty",
        "quantities": [3, 5, 10],
        "total_price_selector": "#total",
        "currency": "ARS",
        "variant_controls": [],
    }
    base.update(extra)
    return base


def test_select_store_discovers_variants_and_volume_discount():
    source = config("select", variant_controls=[{"selector": "#color", "kind": "select", "name": "color"}, {"selector": "#size", "kind": "select", "name": "size"}], quantities=[1, 5], stock_selector="#stock")
    observations = extract_source(source)
    assert len(observations) == 8
    rojo_s_1 = next(o for o in observations if o.variant == {"color": "Rojo", "size": "S"} and o.quantity == 1)
    rojo_s_5 = next(o for o in observations if o.variant == {"color": "Rojo", "size": "S"} and o.quantity == 5)
    assert (rojo_s_1.unit_price, rojo_s_1.displayed_total, rojo_s_1.stock) == ("1000.00", "1000.00", "AVAILABLE")
    assert (rojo_s_5.unit_price, rojo_s_5.displayed_total) == ("900.00", "4500.00")


def test_radio_store_reads_unit_and_total_without_inventing_stock():
    source = config("radio", variant_controls=[{"selector": "input[name=color]", "kind": "radio", "name": "color"}], unit_price_selector="#unit", quantities=[3, 10])
    observations = extract_source(source)
    assert len(observations) == 4
    ten = next(o for o in observations if o.variant == {"color": "Gris"} and o.quantity == 10)
    assert (ten.unit_price, ten.displayed_total, ten.stock) == ("700.00", "7000.00", "UNKNOWN")


def test_missing_or_indicative_price_stays_non_definitive(tmp_path):
    html = tmp_path / "page.html"
    html.write_text('<h1 class="name">X</h1><span id="total">Desde $ 1.000</span>', encoding="utf-8")
    source = config("select", url=html.as_uri(), sku_selector=None, quantity_selector=None, quantities=[1])
    item = extract_source(source)[0]
    assert item.status == "INDICATIVE"
    assert item.unit_price is None and item.displayed_total is None
    assert item.stock == "UNKNOWN"
    html.write_text('<h1 class="name">X</h1>', encoding="utf-8")
    item = extract_source(source)[0]
    assert item.status == "MISSING_PRICE" and item.unit_price is None


def test_inconsistent_unit_total_is_rejected(tmp_path):
    html = tmp_path / "page.html"
    html.write_text('<h1 class="name">X</h1><span id="unit">$ 100</span><span id="total">$ 999</span>', encoding="utf-8")
    source = config("select", url=html.as_uri(), sku_selector=None, quantity_selector=None, quantities=[3], unit_price_selector="#unit")
    item = extract_source(source)[0]
    assert item.status == "INCONSISTENT_PRICE"
    assert item.unit_price is None and item.displayed_total is None


def test_unchanged_total_after_quantity_change_is_stale(tmp_path):
    html = tmp_path / "page.html"
    html.write_text('<h1 class="name">X</h1><input id="qty" value="1"><span id="total">$ 1000</span>', encoding="utf-8")
    source = config("select", url=html.as_uri(), sku_selector=None, quantities=[1, 3])
    first, later = extract_source(source)
    assert first.status == "EXACT"
    assert later.status == "STALE_PRICE"
    assert later.unit_price is None and later.displayed_total is None


def test_hidden_native_select_can_drive_visible_variant_price(tmp_path):
    html = tmp_path / "page.html"
    html.write_text('''<h1 class="name">X</h1><select id="variant" style="display:none"><option value="red">Red</option><option value="blue">Blue</option></select><span id="unit"></span><script>let s=document.querySelector("#variant");function update(){document.querySelector("#unit").textContent=s.value==="red"?"$ 100":"$ 200"}s.addEventListener("change",update);update()</script>''', encoding="utf-8")
    source = config("select", url=html.as_uri(), sku_selector=None, quantity_selector=None, quantities=[1], variant_controls=[{"selector": "#variant", "kind": "select", "name": "color"}], unit_price_selector="#unit", total_price_selector=None)
    rows = extract_source(source)
    assert [(row.variant, row.unit_price) for row in rows] == [({"color": "Red"}, "100.00"), ({"color": "Blue"}, "200.00")]


def test_dependent_select_skips_nonexistent_combinations(tmp_path):
    html = tmp_path / "page.html"
    html.write_text('''<h1 class="name">X</h1><select id="color"><option value="red">Red</option><option value="blue">Blue</option></select><select id="size"></select><span id="unit">$ 100</span><script>let c=document.querySelector("#color"),s=document.querySelector("#size");function update(){s.innerHTML=c.value==="red"?'<option value="s">S</option>':'<option value="m">M</option>'}c.addEventListener("change",update);update()</script>''', encoding="utf-8")
    source = config("select", url=html.as_uri(), sku_selector=None, quantity_selector=None, quantities=[1], variant_controls=[{"selector": "#color", "kind": "select", "name": "color"}, {"selector": "#size", "kind": "select", "name": "size"}], unit_price_selector="#unit", total_price_selector=None, action_timeout_ms=1000)
    rows = extract_source(source)
    assert [row.variant for row in rows] == [{"color": "Red", "size": "S"}, {"color": "Blue", "size": "M"}]


def test_product_select_and_color_buttons_keep_indicative_total(tmp_path):
    html = tmp_path / "page.html"
    html.write_text('''<h1>Quote</h1><select id="product"><option value="shirt">Remera</option><option value="hoodie">Buzo</option></select><select id="size"><option value="S">S</option></select><button class="swatch" aria-label="Negro">N</button><button class="swatch" aria-label="Blanco">B</button><input id="qty" value="3"><span id="total">Desde$3.000</span>''', encoding="utf-8")
    source = config("select", url=html.as_uri(), product_selector="h1", sku_selector=None, quantity_selector="#qty", quantities=[3], variant_controls=[{"selector": "#product", "kind": "select", "name": "producto"}, {"selector": "#size", "kind": "select", "name": "talle"}, {"selector": ".swatch", "kind": "button", "name": "color"}], product_variant_key="producto")
    rows = extract_source(source)
    assert len(rows) == 4
    assert {row.product for row in rows} == {"Remera", "Buzo"}
    assert {row.variant["color"] for row in rows} == {"Negro", "Blanco"}
    assert all(row.status == "INDICATIVE" and row.unit_price is None for row in rows)


def test_configured_variant_subset_bounds_extraction(tmp_path):
    html = tmp_path / "page.html"
    html.write_text('<h1>X</h1><select id="size"><option value="S">S</option><option value="L">L</option></select><span id="unit">$ 100</span>', encoding="utf-8")
    source = config("select", url=html.as_uri(), product_selector="h1", sku_selector=None, quantity_selector=None, quantities=[1], variant_controls=[{"selector": "#size", "kind": "select", "name": "talle", "include": ["L"]}], unit_price_selector="#unit", total_price_selector=None)
    rows = extract_source(source)
    assert len(rows) == 1 and rows[0].variant == {"talle": "L"}


def test_robots_disallow_prevents_page_visit():
    visits = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/robots.txt":
                body = b"User-agent: *\nDisallow: /product\n"
            else:
                visits.append(self.path)
                body = b'<h1 class="name">X</h1><span id="total">$ 100</span>'
            self.send_response(200)
            self.send_header("Content-Type", "text/plain" if self.path == "/robots.txt" else "text/html")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        source = config("select", url=f"http://127.0.0.1:{server.server_port}/product", sku_selector=None, quantity_selector=None, quantities=[1])
        with pytest.raises(PermissionError, match="robots"):
            extract_source(source)
        assert visits == []
    finally:
        server.shutdown()
        server.server_close()


def test_matrix_adapter_reads_each_row_quantity_and_visible_stock():
    source = config("matrix", adapter="matrix", url=(FIXTURES / "workana_matrix.html").resolve().as_uri(), product_selector=".name", sku_selector=".sku", unit_price_selector=".price", total_price_selector=None, quantity_selector=None, quantities=[1, 2], row_selector="#matrix .row", row_name_selector=".label", row_stock_selector=".stock", row_quantity_selector="input", summary_count_selector="#matrix .count", summary_total_selector="#matrix .total")
    rows = extract_source(source)
    assert len(rows) == 4
    assert rows[0].variant == {"displayed_combination": "Chocolate · Talle M"}
    assert (rows[0].stock, rows[0].stock_quantity, rows[0].unit_price, rows[0].displayed_total) == ("AVAILABLE", 4, "1000.00", "1000.00")
    assert rows[1].displayed_total == "2000.00"
    assert rows[2].stock == "UNAVAILABLE"
