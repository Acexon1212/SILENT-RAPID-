#!/usr/bin/env python3
"""Combine cached V16.1 and targeted recovery session CSVs for the original 161 dates."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIELDS = [
    "", "Date", "BID_open", "BID_high", "BID_low", "BID_close",
    "ASK_open", "ASK_high", "ASK_low", "ASK_close", "Spread",
]
ROWS_PER_SESSION = 1140


def original_dates(calendar_path: Path) -> list[str]:
    calendar = json.loads(calendar_path.read_text(encoding="utf-8"))
    year = int(calendar.get("year", 2024))
    excluded = set(calendar.get("excluded_dates", []))
    dates = []
    day = datetime(year, 1, 1).date()
    end = datetime(year, 12, 31).date()
    while day <= end:
        if day.weekday() < 5 and day.isoformat() not in excluded:
            dates.append(day.isoformat())
        day += timedelta(days=1)
    expected = int(calendar.get("expected_included_sessions", 0))
    if expected and len(dates) != expected:
        raise ValueError(f"Calendar expects {expected} dates, derived {len(dates)}")
    return dates


def read_dataset(path: Path) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or ())
        time_column = "Unnamed: 0" if "Unnamed: 0" in fields else "" if "" in fields else None
        if time_column is None:
            raise ValueError(f"{path}: missing timestamp column")
        required = set(FIELDS[1:])
        if not required.issubset(fields):
            raise ValueError(f"{path}: missing columns {sorted(required - fields)}")
        for row in reader:
            grouped.setdefault(row["Date"], []).append({
                "timestamp": row[time_column],
                **{key: row[key] for key in FIELDS[1:]},
            })
    return grouped


def build_combined(primary: Path, supplemental: Path, calendar: Path, output: Path) -> dict:
    dates = original_dates(calendar)
    primary_rows = read_dataset(primary)
    supplemental_rows = read_dataset(supplemental)
    output.mkdir(parents=True, exist_ok=True)
    dataset = output / "xauusd_2024_m1_bid_ask_original161_session.csv.gz"
    sessions = []
    total_rows = 0

    with dataset.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as text:
                writer = csv.writer(text)
                writer.writerow(FIELDS)
                for day in dates:
                    if day in primary_rows:
                        rows = primary_rows[day]
                        source = "primary_178"
                    elif day in supplemental_rows:
                        rows = supplemental_rows[day]
                        source = "targeted_recovery"
                    else:
                        raise FileNotFoundError(f"{day}: missing from both session datasets")
                    if len(rows) != ROWS_PER_SESSION:
                        raise ValueError(f"{day}: expected 1140 rows, got {len(rows)}")
                    expected_start = datetime.fromisoformat(f"{day}T01:00:00+00:00")
                    previous = None
                    digest = hashlib.sha256()
                    for row in rows:
                        stamp = datetime.fromisoformat(row["timestamp"])
                        if stamp.tzinfo is None or stamp.utcoffset().total_seconds() != 0:
                            raise ValueError(f"{day}: timestamp is not explicit UTC")
                        if previous is None and stamp != expected_start:
                            raise ValueError(f"{day}: session does not start at 01:00 UTC")
                        if previous is not None and stamp - previous != timedelta(minutes=1):
                            raise ValueError(f"{day}: missing/duplicate minute at {stamp}")
                        previous = stamp
                        values = [row["timestamp"], day] + [row[key] for key in FIELDS[2:]]
                        writer.writerow(values)
                        digest.update(json.dumps(values, separators=(",", ":")).encode("utf-8"))
                        digest.update(b"\\n")
                    if previous != expected_start + timedelta(minutes=ROWS_PER_SESSION - 1):
                        raise ValueError(f"{day}: session does not end at 19:59 UTC")
                    sessions.append({
                        "date": day,
                        "source": source,
                        "rows": ROWS_PER_SESSION,
                        "canonical_row_sha256": digest.hexdigest(),
                    })
                    total_rows += ROWS_PER_SESSION

    digest = hashlib.sha256()
    with dataset.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    manifest = {
        "manifest_version": 1,
        "dataset_id": "V16-ORIGINAL-161-SESSION-RECONSTRUCTION",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "calendar_manifest": calendar.name,
        "primary_source_artifact": primary.name,
        "supplemental_source_artifact": supplemental.name,
        "included_sessions": len(dates),
        "rows_per_session": ROWS_PER_SESSION,
        "total_rows": total_rows,
        "dataset_file": dataset.name,
        "dataset_file_bytes": dataset.stat().st_size,
        "dataset_file_sha256": digest.hexdigest(),
        "session_window_utc": {"start_inclusive": "01:00:00", "end_inclusive": "19:59:00"},
        "execution_window_utc": "01:00–19:59 only; matches original V16 cell 55 Stage 5 market16 Bars",
        "provenance_caveat": "Current recovered Dukascopy quotes cannot prove byte-for-byte identity with the original Colab downloads or historical point-in-time vendor availability.",
        "sessions": sessions,
    }
    (output / "session_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\\n", encoding="utf-8"
    )
    print(json.dumps({
        "included_sessions": len(dates),
        "rows": total_rows,
        "dataset_sha256": manifest["dataset_file_sha256"],
        "manifest": str(output / "session_manifest.json"),
    }, indent=2))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--primary", type=Path, required=True)
    parser.add_argument("--supplemental", type=Path, required=True)
    parser.add_argument("--calendar", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/v16_original161_session"))
    args = parser.parse_args()
    build_combined(args.primary, args.supplemental, args.calendar, args.output)


if __name__ == "__main__":
    main()
