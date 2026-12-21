#!/usr/bin/env python3
"""Build a hybrid XAUUSD reference dataset without forcing notebook date-count parity."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_full_day_dataset import FIELDS, build_full_day_dataset, decode_bi5

SESSION_SECONDS = range(8 * 3600, 18 * 3600, 60)
EXPECTED_INACTIVE = {"2025-12-25", "2026-01-01", "2026-04-03"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_tail(cache: Path, recovery: dict) -> tuple[list[str], list[str], dict]:
    included, inactive, audit = [], [], {}
    for day in sorted(recovery["dates_with_both_valid_raw_files_list"]):
        bid = decode_bi5(cache / f"{day}_BID.bi5")
        ask = decode_bi5(cache / f"{day}_ASK.bi5")
        if bid.keys() != ask.keys() or not all(s in bid and s in ask for s in SESSION_SECONDS):
            raise ValueError(f"{day}: incomplete BID/ASK session")
        active = sum(
            bid[s][1] > bid[s][2] or ask[s][1] > ask[s][2]
            for s in SESSION_SECONDS
        )
        status = "INCLUDED" if active else "INACTIVE"
        (included if active else inactive).append(day)
        audit[day] = {
            "rows_per_side": len(bid), "session_minutes": 600,
            "active_session_minutes": int(active), "status": status,
            "bid_sha256": sha256_file(cache / f"{day}_BID.bi5"),
            "ask_sha256": sha256_file(cache / f"{day}_ASK.bi5"),
        }
    return included, inactive, audit


def copy_gzip_csv(source: Path, writer: csv.writer) -> dict[str, int]:
    counts: dict[str, int] = {}
    with gzip.open(source, "rt", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        if next(reader, None) != FIELDS:
            raise ValueError(f"{source}: header mismatch")
        previous = ""
        for row in reader:
            if len(row) != len(FIELDS) or row[1] < previous:
                raise ValueError(f"{source}: malformed or unordered rows")
            previous = row[1]
            counts[row[1]] = counts.get(row[1], 0) + 1
            writer.writerow(row)
    return counts


def merge(mirror_dir: Path, tail_cache: Path, tail_recovery_path: Path, output: Path) -> dict:
    mirror_manifest = json.loads((mirror_dir / "dataset_manifest.json").read_text())
    mirror_csv = mirror_dir / "xauusd_tick_mirror_m1_full_day.csv.gz"
    recovery = json.loads(tail_recovery_path.read_text())
    tail_dates, tail_inactive, tail_audit = audit_tail(tail_cache, recovery)

    tail_calendar_path = output / "tail_calendar.json"
    output.mkdir(parents=True, exist_ok=True)
    tail_calendar = {
        "dataset_id": "XAUUSD-DIRECT-BI5-DECEMBER-2026-TAIL",
        "included_dates": tail_dates,
        "expected_included_sessions": len(tail_dates),
        "calendar_rule_match": False,
        "calendar_parity_status": "TAIL_SUBSET_ONLY",
        "exact_original_date_list_preserved": False,
    }
    tail_calendar_path.write_text(json.dumps(tail_calendar, indent=2) + "\n")
    tail_dir = output / "tail_bi5"
    tail_manifest = build_full_day_dataset(
        tail_cache, tail_calendar_path, tail_dir,
        dataset_name="xauusd_tail_bi5_m1_full_day.csv.gz",
    )
    tail_csv = tail_dir / "xauusd_tail_bi5_m1_full_day.csv.gz"

    mirror_sessions = [x["date"] for x in mirror_manifest["synthetic_minutes_by_session"]]
    if set(mirror_sessions) & set(tail_dates):
        raise ValueError("Mirror and tail sessions overlap")
    if max(mirror_sessions) >= min(tail_dates):
        raise ValueError("Expected mirror dates to precede tail dates")

    output.mkdir(parents=True, exist_ok=True)
    dataset = output / "xauusd_hybrid_m1_full_day.csv.gz"
    counts: dict[str, int] = {}
    with dataset.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
            import io
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as text:
                writer = csv.writer(text)
                writer.writerow(FIELDS)
                for source in (mirror_csv, tail_csv):
                    for day, rows in copy_gzip_csv(source, writer).items():
                        if day in counts:
                            raise ValueError(f"Duplicate date {day}")
                        counts[day] = rows
    bad = {day: rows for day, rows in counts.items() if rows != 1440}
    if bad:
        raise ValueError(f"Sessions without exactly 1,440 rows: {bad}")

    dates = sorted(counts)
    inactive = sorted(set(mirror_manifest.get("inactive_dates", [])) | set(tail_inactive))
    complete_dates = len(dates) + len(inactive)
    calendar_match = (
        len(dates) == 245 and complete_dates == 248
        and set(inactive) == EXPECTED_INACTIVE
        and dates[0] == "2025-12-23" and dates[-1] == "2026-12-18"
    )
    recovered_tail_set = set(tail_dates)
    incomplete_weekdays = [
        x["date"] for x in mirror_manifest.get("daily_audit", [])
        if x.get("status") == "INCOMPLETE_08_18_SESSION"
        and datetime.fromisoformat(x["date"]).weekday() < 5
        and x["date"] not in recovered_tail_set
    ]
    manifest = {
        "dataset_id": "XAUUSD-HYBRID-REFERENCE-2025-12-23_TO_2026-12-18",
        "classification": "HYBRID_REFERENCE_ONLY",
        "source": "Dukascopy-origin weekly tick-mirror M1 through 2026-12-04 plus direct Dukascopy BI5 tail",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "mirror_sessions": len(mirror_sessions),
        "direct_bi5_tail_sessions": len(tail_dates),
        "included_sessions": len(dates),
        "inactive_dates": inactive,
        "incomplete_weekdays_in_mirror_period": incomplete_weekdays,
        "complete_dates_including_inactive": complete_dates,
        "expected_included_sessions_from_notebook": 245,
        "expected_complete_dates_from_notebook": 248,
        "calendar_rule_match": calendar_match,
        "calendar_parity_status": "MATCH" if calendar_match else "MISMATCH_SOURCE_DATE_COUNT",
        "exact_original_date_list_preserved": False,
        "rows_per_session": 1440,
        "total_rows": sum(counts.values()),
        "first_session_date": dates[0],
        "last_session_date": dates[-1],
        "dataset_file": dataset.name,
        "dataset_file_bytes": dataset.stat().st_size,
        "dataset_file_sha256": sha256_file(dataset),
        "mirror_dataset_sha256": mirror_manifest.get("dataset_file_sha256"),
        "tail_bi5_dataset_sha256": tail_manifest.get("dataset_file_sha256"),
        "tail_session_audit": tail_audit,
        "synthetic_minutes_in_mirror": sum(
            int(x.get("synthetic_full_day_minutes", 0))
            for x in mirror_manifest.get("synthetic_minutes_by_session", [])
        ),
        "limitations": [
            "Both data paths have Dukascopy-origin provenance; neither verifies TradeWill fills.",
            "Mirror tick-to-M1 candles can differ from native BI5 candles; mirror synthetic minutes are counted.",
            "The original notebook's exact 245-date list was not preserved.",
            "Do not discard source-qualified dates to force the expected 245 count.",
            "This hybrid dataset is not exact V13.4 parity or untouched out-of-sample validation.",
        ],
    }
    (output / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    with (output / "daily_session_counts.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Date", "Rows", "Source"])
        for day in mirror_sessions:
            writer.writerow([day, counts[day], "TICK_MIRROR_M1"])
        for day in tail_dates:
            writer.writerow([day, counts[day], "DIRECT_BI5"])
    print(json.dumps({
        "mirror_sessions": len(mirror_sessions),
        "tail_sessions": len(tail_dates),
        "combined_sessions": len(dates),
        "inactive_dates": inactive,
        "incomplete_weekdays": incomplete_weekdays,
        "calendar_rule_match": calendar_match,
        "dataset_sha256": manifest["dataset_file_sha256"],
    }, indent=2))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mirror-dir", type=Path, required=True)
    parser.add_argument("--tail-cache", type=Path, required=True)
    parser.add_argument("--tail-recovery-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/xauusd_hybrid"))
    args = parser.parse_args()
    merge(args.mirror_dir, args.tail_cache, args.tail_recovery_manifest, args.output)


if __name__ == "__main__":
    main()
