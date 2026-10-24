from __future__ import annotations

import csv
import json
from pathlib import Path
import sqlite3

from .model import Observation


class History:
    def __init__(self, db_path: str | Path, evidence_dir: str | Path):
        self.db_path = Path(db_path)
        self.evidence_dir = Path(evidence_dir)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, started_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS observations (
                    id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(run_id),
                    identity TEXT NOT NULL, source TEXT NOT NULL, observed_at TEXT NOT NULL,
                    data_json TEXT NOT NULL, UNIQUE(run_id, identity)
                );
                CREATE INDEX IF NOT EXISTS observations_identity ON observations(identity, id);
                CREATE TABLE IF NOT EXISTS changes (
                    id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, identity TEXT NOT NULL,
                    field TEXT NOT NULL, old_value TEXT, new_value TEXT
                );
            """)

    def start_run(self, run_id: str, started_at: str | None = None) -> None:
        from datetime import datetime, timezone
        with sqlite3.connect(self.db_path) as db:
            db.execute("INSERT INTO runs VALUES (?, ?)", (run_id, started_at or datetime.now(timezone.utc).isoformat()))

    def add(self, run_id: str, observation: Observation) -> bool:
        data = observation.public_dict()
        evidence_path = self.evidence_dir / f"{observation.content_hash}.html"
        if not evidence_path.exists():
            evidence_path.write_text(observation.raw_html, encoding="utf-8")
        data["evidence_file"] = str(evidence_path)
        with sqlite3.connect(self.db_path) as db:
            previous = db.execute("SELECT data_json FROM observations WHERE identity=? AND run_id<>? ORDER BY id DESC LIMIT 1", (observation.identity, run_id)).fetchone()
            inserted = db.execute("INSERT OR IGNORE INTO observations(run_id, identity, source, observed_at, data_json) VALUES (?, ?, ?, ?, ?)", (run_id, observation.identity, observation.source, observation.observed_at, json.dumps(data, ensure_ascii=False))).rowcount
            if not inserted:
                return False
            if previous:
                old = json.loads(previous[0])
                for field in ("unit_price", "displayed_total", "stock", "status"):
                    if old[field] != data[field]:
                        db.execute("INSERT INTO changes(run_id, identity, field, old_value, new_value) VALUES (?, ?, ?, ?, ?)", (run_id, observation.identity, field, old[field], data[field]))
        return True

    def export(self, run_id: str, output_dir: str | Path) -> list[dict]:
        output = Path(output_dir)
        output.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as db:
            rows = [json.loads(row[0]) for row in db.execute("SELECT data_json FROM observations WHERE run_id=? ORDER BY id", (run_id,))]
        (output / f"{run_id}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        fields = ["source", "product", "product_id", "variant", "quantity", "currency", "unit_price", "displayed_total", "indicative_unit_price", "indicative_total", "stock", "stock_quantity", "url", "observed_at", "status", "evidence", "content_hash", "evidence_file"]
        with (output / f"{run_id}.csv").open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            for row in rows:
                writer.writerow({key: json.dumps(row[key], ensure_ascii=False, sort_keys=True) if isinstance(row.get(key), dict) else row.get(key) for key in fields})
        return rows
