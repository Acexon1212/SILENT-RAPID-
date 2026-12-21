#!/usr/bin/env python3
"""Reconstruct the original V13 245-session calendar from raw BID/ASK BI5 cache."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import lzma
import struct
from datetime import date, timedelta
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def decode_bi5_records(path: Path) -> dict[int, tuple[float, float, float, float]]:
    payload = lzma.decompress(path.read_bytes())
    if not payload or len(payload) % 24:
        raise ValueError(f"{path}: invalid BI5 record length")
    decoded = {}
    previous = -1
    for offset in range(0, len(payload), 24):
        seconds, open_, close, low, high, _volume = struct.unpack_from(">6I", payload, offset)
        if seconds >= 86400 or seconds % 60 or seconds <= previous:
            raise ValueError(f"{path}: invalid or unordered BI5 timestamp")
        previous = seconds
        decoded[seconds] = (open_ / 1000.0, high / 1000.0, low / 1000.0, close / 1000.0)
    return decoded


def build_calendar(cache: Path, spec_path: Path, output: Path) -> dict:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    start = date.fromisoformat(spec["date_range"]["start_inclusive"])
    end = date.fromisoformat(spec["date_range"]["end_inclusive"])
    expected_inactive = set(spec["original_v5_inactive_dates"])
    expected_weekdays = int(spec["weekday_dates_expected"])
    expected_complete = int(spec["original_v2_complete_sessions"])
    expected_included = int(spec["expected_final_v13_development_sessions"])
    inactive_expected_count = int(spec["expected_inactive_sessions"])

    days = []
    day = start
    while day <= end:
        if day.weekday() < 5:
            days.append(day.isoformat())
        day += timedelta(days=1)
    if len(days) != expected_weekdays:
        raise ValueError(f"Spec expects {expected_weekdays} weekdays, derived {len(days)}")

    records = []
    complete_dates = []
    inactive_dates = []
    included_dates = []

    for day in days:
        bid_path = cache / f"{day}_BID.bi5"
        ask_path = cache / f"{day}_ASK.bi5"
        if not bid_path.exists() or not ask_path.exists():
            records.append({
                "date": day,
                "status": "MISSING_RAW",
                "session_rows": 0,
                "active_minutes": None,
                "bid_sha256": None,
                "ask_sha256": None,
            })
            continue
        try:
            bid = decode_bi5_records(bid_path)
            ask = decode_bi5_records(ask_path)
        except (ValueError, OSError, EOFError) as exc:
            records.append({
                "date": day,
                "status": "INVALID_RAW",
                "session_rows": 0,
                "active_minutes": None,
                "bid_sha256": sha256_file(bid_path),
                "ask_sha256": sha256_file(ask_path),
                "error": str(exc),
            })
            continue
        if bid.keys() != ask.keys():
            records.append({
                "date": day,
                "status": "BID_ASK_TIMESTAMP_MISMATCH",
                "session_rows": 0,
                "active_minutes": None,
                "bid_sha256": sha256_file(bid_path),
                "ask_sha256": sha256_file(ask_path),
            })
            continue

        session_seconds = range(8 * 3600, 18 * 3600, 60)
        active_minutes = sum(
            1
            for second in session_seconds
            if second in bid and second in ask and (
                bid[second][1] > bid[second][2]
                or ask[second][1] > ask[second][2]
            )
        )
        rows = sum(1 for second in session_seconds if second in bid and second in ask)
        full_day_seconds = set(range(0, 86400, 60))
        full_day_complete = set(bid) == full_day_seconds and set(ask) == full_day_seconds
        if rows != 600:
            status = "INCOMPLETE_SESSION"
        else:
            complete_dates.append(day)
            if active_minutes == 0:
                status = "INACTIVE"
                inactive_dates.append(day)
            else:
                status = "INCLUDED"
                included_dates.append(day)
        records.append({
            "date": day,
            "status": status,
            "session_rows": rows,
            "active_minutes": active_minutes,
            "bid_full_day_rows": len(bid),
            "ask_full_day_rows": len(ask),
            "full_day_complete": full_day_complete,
            "bid_sha256": sha256_file(bid_path),
            "ask_sha256": sha256_file(ask_path),
        })

    inactive_match = set(inactive_dates) == expected_inactive
    calendar_match = (
        len(complete_dates) == expected_complete
        and len(inactive_dates) == inactive_expected_count
        and inactive_match
        and len(included_dates) == expected_included
        and bool(included_dates)
        and included_dates[0] == spec["original_v5_first_timestamp_utc"][:10]
        and included_dates[-1] == spec["original_v5_last_timestamp_utc"][:10]
    )
    full_day_missing = [
        row["date"] for row in records
        if row["status"] == "INCLUDED" and not row["full_day_complete"]
    ]
    full_day_complete = not full_day_missing
    if calendar_match and full_day_complete:
        parity_status = "RULE_AND_COUNTS_MATCH_DATE_LIST_UNVERIFIED"
    elif calendar_match:
        parity_status = "RULE_MATCH_FULL_DAY_QUOTES_INCOMPLETE"
    else:
        parity_status = "UNVERIFIED"
    manifest = {
        "manifest_version": 1,
        "calendar_id": "V13-ORIGINAL-245-DEVELOPMENT-CALENDAR",
        "source_spec": spec_path.name,
        "date_range": spec["date_range"],
        "weekday_dates_requested": len(days),
        "complete_600_row_sessions": len(complete_dates),
        "inactive_dates": inactive_dates,
        "expected_inactive_dates": sorted(expected_inactive),
        "included_sessions": len(included_dates),
        "expected_included_sessions": expected_included,
        "dataset_id": "V13-ORIGINAL-245-FULL-DAY-QUOTES",
        "included_dates": included_dates,
        "calendar_rule_match": calendar_match,
        "full_day_quotes_complete_for_all_included": full_day_complete,
        "full_day_missing_included_dates": full_day_missing,
        "exact_original_date_list_preserved": False,
        "calendar_parity_status": parity_status,
        "provenance_caveat": "Current recovered BI5 files cannot prove byte-for-byte identity with the original Colab downloads or historical point-in-time availability.",
        "daily_audit": records,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "v13_245_development_calendar.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    with (output / "v13_245_daily_audit.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = sorted({key for row in records for key in row})
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print(json.dumps({
        "requested_weekdays": len(days),
        "complete_sessions": len(complete_dates),
        "inactive_sessions": len(inactive_dates),
        "included_sessions": len(included_dates),
        "calendar_parity_status": manifest["calendar_parity_status"],
    }, indent=2))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/v13_245_calendar"))
    args = parser.parse_args()
    build_calendar(args.cache, args.spec, args.output)


if __name__ == "__main__":
    main()
