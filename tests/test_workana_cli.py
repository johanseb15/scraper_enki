import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


FIXTURES = Path(__file__).parent / "fixtures"


def sources():
    return [
        {"source": "select", "allowed": True, "url": (FIXTURES / "workana_select.html").resolve().as_uri(), "product_selector": ".name", "sku_selector": ".sku", "variant_controls": [{"selector": "#color", "kind": "select", "name": "color"}, {"selector": "#size", "kind": "select", "name": "size"}], "quantity_selector": "#qty", "quantities": [1, 5], "total_price_selector": "#total", "stock_selector": "#stock", "currency": "ARS"},
        {"source": "radio", "allowed": True, "url": (FIXTURES / "workana_radio.html").resolve().as_uri(), "product_selector": ".name", "sku_selector": ".sku", "variant_controls": [{"selector": "input[name=color]", "kind": "radio", "name": "color"}], "quantity_selector": "#qty", "quantities": [3, 10], "unit_price_selector": "#unit", "total_price_selector": "#total", "currency": "ARS"},
    ]


def test_cli_e2e_two_local_stores_and_selection(tmp_path):
    config = tmp_path / "sources.json"
    config.write_text(json.dumps({"sources": sources()}), encoding="utf-8")
    output = tmp_path / "output"
    result = subprocess.run([sys.executable, "-m", "src.workana.cli", "--config", str(config), "--output", str(output), "--source", "radio"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((output / "latest.json").read_text(encoding="utf-8"))
    assert report["sources"]["radio"]["status"] == "OK"
    assert report["sources"]["radio"]["observations"] == 4
    assert "select" not in report["sources"]
    assert (output / f'{report["run_id"]}.csv').exists()
    assert (output / "history.sqlite").exists()


def test_cli_rejects_unallowed_source_and_existing_lock(tmp_path):
    config = tmp_path / "sources.json"
    entries = sources()
    entries[0]["allowed"] = False
    config.write_text(json.dumps({"sources": entries}), encoding="utf-8")
    output = tmp_path / "output"
    result = subprocess.run([sys.executable, "-m", "src.workana.cli", "--config", str(config), "--output", str(output), "--source", "select"], capture_output=True, text=True)
    assert result.returncode != 0
    output.mkdir(exist_ok=True)
    (output / ".run.lock").write_text("busy", encoding="utf-8")
    result = subprocess.run([sys.executable, "-m", "src.workana.cli", "--config", str(config), "--output", str(output), "--source", "radio"], capture_output=True, text=True)
    assert result.returncode != 0
    assert "concurrent" in result.stderr.lower()


def test_cli_e2e_exports_both_local_store_structures(tmp_path):
    config = tmp_path / "sources.json"
    config.write_text(json.dumps({"sources": sources()}), encoding="utf-8")
    output = tmp_path / "output"
    result = subprocess.run([sys.executable, "-m", "src.workana.cli", "--config", str(config), "--output", str(output)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((output / "latest.json").read_text(encoding="utf-8"))
    assert report["observation_count"] == 12
    assert set(report["sources"]) == {"select", "radio"}
    rows = json.loads((output / f'{report["run_id"]}.json').read_text(encoding="utf-8"))
    assert len(rows) == 12
    assert any(row["product"] == "Remera lisa" and row["quantity"] == 5 and row["unit_price"] == "900.00" for row in rows)
    assert any(row["product"] == "Buzo base" and row["quantity"] == 10 and row["unit_price"] == "700.00" for row in rows)


def test_cli_rejects_enabled_profile_without_price_selector(tmp_path):
    config = tmp_path / "sources.json"
    entry = sources()[0]
    entry.pop("total_price_selector")
    config.write_text(json.dumps({"sources": [entry]}), encoding="utf-8")
    result = subprocess.run([sys.executable, "-m", "src.workana.cli", "--config", str(config), "--output", str(tmp_path / "out")], capture_output=True, text=True)
    assert result.returncode == 2
    assert "price selector" in result.stderr.lower()


@pytest.mark.skipif(shutil.which("powershell.exe") is None, reason="Windows PowerShell required")
def test_windows_runner_executes_local_fixture(tmp_path):
    config = tmp_path / "sources.json"
    config.write_text(json.dumps({"sources": [sources()[1]]}), encoding="utf-8")
    output = tmp_path / "output"
    runner = Path(__file__).parents[1] / "scripts" / "run_workana.ps1"
    result = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(runner), "-Config", str(config), "-Output", str(output)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((output / "latest.json").read_text(encoding="utf-8"))
    assert report["observation_count"] == 4
