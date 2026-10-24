from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

from .extractor import extract_source
from .storage import History


def run(config_path: Path, output: Path, selected: list[str]) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    registry = config["sources"]
    names = [item["source"] for item in registry]
    if len(set(names)) != len(names):
        raise ValueError("duplicate source IDs")
    if selected and not set(selected).issubset(names):
        raise ValueError("unknown source")
    sources = [item for item in registry if not selected or item["source"] in selected]
    if not sources or any(item.get("allowed") is not True for item in sources):
        raise ValueError("source is not explicitly allowed")
    for item in sources:
        if not item.get("unit_price_selector") and not item.get("total_price_selector"):
            raise ValueError(f"price selector required for {item['source']}")
        if not item.get("product_selector"):
            raise ValueError(f"product selector required for {item['source']}")
    output.mkdir(parents=True, exist_ok=True)
    lock = output / ".run.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise RuntimeError("concurrent run blocked; inspect and remove stale .run.lock after confirming no runner exists") from exc
    try:
        with os.fdopen(descriptor, "w") as file:
            file.write(str(os.getpid()))
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
        history = History(output / "history.sqlite", output / "evidence")
        history.start_run(run_id)
        report = {"run_id": run_id, "started_at": datetime.now(timezone.utc).isoformat(), "sources": {}}
        for source in sources:
            name = source["source"]
            try:
                observations = extract_source(source)
                inserted = sum(history.add(run_id, item) for item in observations)
                report["sources"][name] = {"status": "OK", "observations": inserted, "url": source["url"]}
            except Exception as exc:
                report["sources"][name] = {"status": "ERROR", "error_type": type(exc).__name__, "error": str(exc), "url": source["url"]}
        rows = history.export(run_id, output)
        report["observation_count"] = len(rows)
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        (output / f"{run_id}.report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        (output / "latest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report
    finally:
        lock.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Vyntrava / Enki: monitor comercial local")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        report = run(args.config, args.output, args.source)
        print(json.dumps(report, ensure_ascii=False))
        return 1 if any(source["status"] != "OK" for source in report["sources"].values()) else 0
    except (ValueError, RuntimeError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
