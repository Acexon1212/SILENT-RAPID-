#!/usr/bin/env python3
"""Build immutable SHA-256 manifests for recovered XAUUSD BID/ASK M1 datasets."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

SOURCE = "Dukascopy historical datafeed"
SOURCE_URL = "https://datafeed.dukascopy.com/datafeed/XAUUSD"
SESSION_START_UTC = "01:00:00"
SESSION_END_UTC_EXCLUSIVE = "20:00:00"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(dataset: Path, audit: Path | None = None) -> dict:
    grouped: dict[str, list[bytes]] = defaultdict(list)
    row_count = 0
    first_timestamp = None
    last_timestamp = None
    with gzip.open(dataset, "rt", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        timestamp_column = "Unnamed: 0" if "Unnamed: 0" in fields else "" if "" in fields else None
        if timestamp_column is None:
            raise ValueError("Dataset has no source timestamp/index column")
        required = {"Date", "BID_open", "BID_high", "BID_low", "BID_close",
                    "ASK_open", "ASK_high", "ASK_low", "ASK_close", "Spread"}
        missing = required - set(fields)
        if missing:
            raise ValueError(f"Dataset missing columns: {sorted(missing)}")
        for row in reader:
            stamp = row[timestamp_column]
            parsed = datetime.fromisoformat(stamp)
            if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0:
                raise ValueError(f"Timestamp is not explicitly UTC: {stamp}")
            if first_timestamp is None:
                first_timestamp = stamp
            last_timestamp = stamp
            canonical = json.dumps(
                {key: row[key] for key in fields},
                sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
            grouped[row["Date"]].append(canonical)
            row_count += 1

    sessions = []
    for day, rows in sorted(grouped.items()):
        digest = hashlib.sha256()
        for row in rows:
            digest.update(row)
            digest.update(b"\\n")
        sessions.append({
            "date": day,
            "rows": len(rows),
            "canonical_row_sha256": digest.hexdigest(),
            "expected_rows": 1140,
            "row_count_valid": len(rows) == 1140,
        })

    audit_summary = None
    if audit and audit.exists():
        with audit.open("r", newline="", encoding="utf-8") as handle:
            audit_rows = list(csv.DictReader(handle))
        counts: dict[str, int] = defaultdict(int)
        for row in audit_rows:
            counts[row.get("Status", "UNKNOWN")] += 1
        audit_summary = {"days_audited": len(audit_rows), "status_counts": dict(sorted(counts.items()))}

    return {
        "manifest_version": 1,
        "dataset_id": dataset.stem.replace(".csv", ""),
        "source": SOURCE,
        "source_base_url": SOURCE_URL,
        "source_timestamp_convention": "BI5 seconds-from-midnight decoded as UTC; output timestamps explicitly timezone-aware UTC",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "session_window_utc": {"start_inclusive": SESSION_START_UTC, "end_exclusive": SESSION_END_UTC_EXCLUSIVE},
        "execution_caveat": "Historical Dukascopy quotes are a proxy feed, not BTCDana-native executable quotes. Retrieval time does not prove point-in-time public availability at the historical decision time.",
        "dataset_file": dataset.name,
        "dataset_file_bytes": dataset.stat().st_size,
        "dataset_file_sha256": sha256_file(dataset),
        "row_count": row_count,
        "session_count": len(sessions),
        "first_timestamp_utc": first_timestamp,
        "last_timestamp_utc": last_timestamp,
        "all_sessions_have_1140_rows": all(item["row_count_valid"] for item in sessions),
        "audit_summary": audit_summary,
        "sessions": sessions,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dataset_manifest.json"))
    args = parser.parse_args()
    manifest = build_manifest(args.dataset, args.audit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({
        "dataset_sha256": manifest["dataset_file_sha256"],
        "sessions": manifest["session_count"],
        "rows": manifest["row_count"],
        "all_sessions_have_1140_rows": manifest["all_sessions_have_1140_rows"],
        "output": str(args.output),
    }, indent=2))
    return 0 if manifest["all_sessions_have_1140_rows"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
