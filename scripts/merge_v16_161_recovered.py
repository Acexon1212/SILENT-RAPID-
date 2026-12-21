#!/usr/bin/env python3
"""Merge V16.1 base quotes with recovered original-date quotes into the 161-date sample."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import heapq
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_dates(calendar: dict) -> list[str]:
    start = date.fromisoformat(calendar.get("start_date", "2024-01-02"))
    end = date.fromisoformat(calendar.get("end_date", "2024-12-31"))
    excluded = set(calendar.get("excluded_dates", []))
    weekdays = []
    day = start
    while day <= end:
        if day.weekday() < 5:
            weekdays.append(day.isoformat())
        day += timedelta(days=1)
    expected_weekdays = calendar.get("expected_weekdays")
    if expected_weekdays is not None and len(weekdays) != int(expected_weekdays):
        raise ValueError(
            f"Calendar expects {expected_weekdays} weekdays, reconstructed {len(weekdays)}"
        )
    dates = [value for value in weekdays if value not in excluded]
    expected = int(calendar.get("expected_included_sessions", 161))
    if len(dates) != expected:
        raise ValueError(f"Calendar expects {expected} included weekdays, reconstructed {len(dates)}")
    return dates


def read_header(path: Path) -> list[str]:
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        return next(reader)


def iter_dataset(path: Path, label: str):
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames or [])
        time_column = "Unnamed: 0" if "Unnamed: 0" in fields else "" if "" in fields else None
        if time_column is None:
            raise ValueError(f"{path}: missing timestamp/index column")
        required = {
            "Date", "BID_open", "BID_close", "BID_low", "BID_high",
            "ASK_open", "ASK_close", "ASK_low", "ASK_high", "Spread",
        }
        missing = required - set(fields)
        if missing:
            raise ValueError(f"{path}: missing required columns {sorted(missing)}")
        for row in reader:
            timestamp = row[time_column]
            yield timestamp, row["Date"], row, label


def merge_datasets(base_path: Path, recovery_path: Path, calendar_path: Path, output_dir: Path) -> dict:
    calendar = json.loads(calendar_path.read_text(encoding="utf-8"))
    dates = expected_dates(calendar)
    date_set = set(dates)
    expected_count = len(dates)

    base_header = read_header(base_path)
    recovery_header = read_header(recovery_path)
    if base_header != recovery_header:
        raise ValueError("Base and recovered CSV schemas differ")
    base_iter = iter_dataset(base_path, "V16.1_BASE_178")
    recovery_iter = iter_dataset(recovery_path, "V16.2_RECOVERED_48")
    merged = heapq.merge(base_iter, recovery_iter, key=lambda item: item[0])

    output_dir.mkdir(parents=True, exist_ok=True)
    final_path = output_dir / "xauusd_2024_m1_bid_ask_legacy_161.csv.gz"
    temp_path = final_path.with_suffix(final_path.suffix + ".tmp")
    audit_rows = []
    date_counts = {}
    date_hashes = {}
    first_times = {}
    last_times = {}
    last_timestamp = None
    last_row = None
    header = None
    current_date = None
    current_hash = None
    row_count = 0

    try:
        with gzip.open(temp_path, "wt", newline="", encoding="utf-8") as handle:
            writer = None
            for timestamp, date_text, row, _source in merged:
                if date_text not in date_set:
                    continue
                if header is None:
                    # Preserve the identical source schema and column order.
                    header = base_header
                    writer = csv.DictWriter(handle, fieldnames=header, extrasaction="ignore")
                    writer.writeheader()
                parsed = datetime.fromisoformat(timestamp)
                if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
                    raise ValueError(f"{timestamp}: timestamp must be UTC")
                if parsed.date().isoformat() != date_text:
                    raise ValueError(f"{timestamp}: Date column does not match timestamp")
                if not (parsed.hour >= 1 and parsed.hour < 20):
                    raise ValueError(f"{timestamp}: outside 01:00–19:59 UTC session")
                if parsed.hour == 19 and parsed.minute == 59:
                    # Last bar is part of the source dataset but never an entry bar.
                    pass
                if last_timestamp is not None and timestamp == last_timestamp:
                    if last_row != row:
                        raise ValueError(f"{timestamp}: conflicting duplicate quote between sources")
                    continue
                if last_timestamp is not None and timestamp < last_timestamp:
                    raise ValueError(f"{timestamp}: merged sources are not chronologically ordered")
                last_timestamp = timestamp
                last_row = row
                if current_date != date_text:
                    if current_date is not None:
                        if date_counts[current_date] != 1140:
                            raise ValueError(f"{current_date}: expected 1140 rows, got {date_counts[current_date]}")
                        date_hashes[current_date] = current_hash.hexdigest()
                    current_date = date_text
                    current_hash = hashlib.sha256()
                    date_counts[current_date] = 0
                    first_times[current_date] = timestamp
                if date_counts[current_date] == 0:
                    expected_time = datetime.fromisoformat(f"{date_text}T01:00:00+00:00")
                else:
                    expected_time += timedelta(minutes=1)
                if parsed != expected_time:
                    raise ValueError(f"{date_text}: timestamp gap or disorder at {timestamp}")
                writer.writerow(row)
                canonical = "|".join(row.get(column, "") for column in header) + "\n"
                current_hash.update(canonical.encode("utf-8"))
                date_counts[current_date] += 1
                last_times[current_date] = timestamp
                row_count += 1
            if current_date is not None:
                if date_counts[current_date] != 1140:
                    raise ValueError(f"{current_date}: expected 1140 rows, got {date_counts[current_date]}")
                date_hashes[current_date] = current_hash.hexdigest()
        missing_dates = sorted(date_set - set(date_counts))
        extra_dates = sorted(set(date_counts) - date_set)
        if missing_dates or extra_dates or len(date_counts) != expected_count or row_count != expected_count * 1140:
            raise ValueError(
                f"date merge incomplete: missing={missing_dates[:10]}, extra={extra_dates[:10]}, "
                f"dates={len(date_counts)}, rows={row_count}"
            )
        os.replace(temp_path, final_path)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise

    for date_text in dates:
        audit_rows.append({
            "Date": date_text,
            "Status": "INCLUDED",
            "Rows": date_counts[date_text],
            "FirstTimestamp": first_times[date_text],
            "LastTimestamp": last_times[date_text],
            "RowSHA256": date_hashes[date_text],
        })
    audit_path = output_dir / "data_quality_audit.csv"
    with audit_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(audit_rows[0]))
        writer.writeheader()
        writer.writerows(audit_rows)

    manifest = {
        "manifest_id": "V16-ORIGINAL-161-MERGED-RECONSTRUCTION",
        "calendar_manifest_id": calendar.get("manifest_id"),
        "expected_sessions": expected_count,
        "included_sessions": len(date_counts),
        "rows": row_count,
        "first_date": dates[0],
        "last_date": dates[-1],
        "source_base_file": base_path.name,
        "source_base_sha256": sha256_file(base_path),
        "source_recovery_file": recovery_path.name,
        "source_recovery_sha256": sha256_file(recovery_path),
        "merged_file": final_path.name,
        "merged_file_sha256": sha256_file(final_path),
        "per_date_quote_hashes": date_hashes,
        "timestamp_validation": "UTC minute cadence, 01:00–19:59, 1,140 rows per date",
        "exact_original_quote_hashes_preserved": False,
        "classification": "DATE_MATCHED_RECONSTRUCTION_NOT_EXACT_NOTEBOOK_QUOTE_PARITY",
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-csv-gz", type=Path, required=True)
    parser.add_argument("--recovery-csv-gz", type=Path, required=True)
    parser.add_argument("--calendar-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = merge_datasets(args.base_csv_gz, args.recovery_csv_gz, args.calendar_json, args.output_dir)
    print(json.dumps({
        "included_sessions": result["included_sessions"],
        "rows": result["rows"],
        "first_date": result["first_date"],
        "last_date": result["last_date"],
        "merged_sha256": result["merged_file_sha256"],
    }, indent=2))


if __name__ == "__main__":
    main()
