#!/usr/bin/env python3
"""Rebuild full 24-hour XAUUSD BID/ASK sessions from immutable Dukascopy BI5 cache."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import lzma
import struct
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


FIELDS = [
    "", "Date", "BID_open", "BID_high", "BID_low", "BID_close",
    "ASK_open", "ASK_high", "ASK_low", "ASK_close", "Spread",
]
ROWS_PER_DAY = 1440


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def decode_bi5(path: Path) -> dict[int, tuple[float, float, float, float]]:
    payload = lzma.decompress(path.read_bytes())
    if not payload or len(payload) % 24:
        raise ValueError(f"{path}: invalid BI5 record length")
    decoded: dict[int, tuple[float, float, float, float]] = {}
    previous = -1
    for offset in range(0, len(payload), 24):
        seconds, open_, close, low, high, _volume = struct.unpack_from(">6I", payload, offset)
        if seconds >= 86400 or seconds % 60 or seconds <= previous:
            raise ValueError(f"{path}: invalid or unordered seconds-from-midnight")
        previous = seconds
        decoded[seconds] = (
            open_ / 1000.0, high / 1000.0, low / 1000.0, close / 1000.0
        )
    expected = set(range(0, 86400, 60))
    if set(decoded) != expected:
        raise ValueError(f"{path}: expected 1,440 full-day minute timestamps, got {len(decoded)}")
    return decoded


def included_dates(calendar: dict) -> list[str]:
    if calendar.get("included_dates"):
        dates = sorted(set(calendar["included_dates"]))
    else:
        year = int(calendar.get("year", 2024))
        excluded = set(calendar.get("excluded_dates", []))
        start = date(year, 1, 1)
        end = date(year, 12, 31)
        dates = []
        day = start
        while day <= end:
            if day.weekday() < 5 and day.isoformat() not in excluded:
                dates.append(day.isoformat())
            day += timedelta(days=1)
    expected = calendar.get("expected_included_sessions")
    if expected is not None and len(dates) != int(expected):
        raise ValueError(f"Calendar expects {expected} included dates, derived {len(dates)}")
    if not dates:
        raise ValueError("Calendar contains no included dates")
    return dates


def build_full_day_dataset(cache: Path, calendar_path: Path, output: Path, dataset_name: str | None = None) -> dict:
    calendar = json.loads(calendar_path.read_text(encoding="utf-8"))
    dates = included_dates(calendar)
    output.mkdir(parents=True, exist_ok=True)
    dataset = output / (dataset_name or "xauusd_2024_m1_bid_ask_full_day_original161.csv.gz")
    sessions = []
    total_rows = 0

    with dataset.open("wb") as raw_file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_file, mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as text_file:
                writer = csv.writer(text_file)
                writer.writerow(FIELDS)
                for day in dates:
                    bid_path = cache / f"{day}_BID.bi5"
                    ask_path = cache / f"{day}_ASK.bi5"
                    if not bid_path.exists() or not ask_path.exists():
                        missing = [str(p) for p in (bid_path, ask_path) if not p.exists()]
                        raise FileNotFoundError(f"{day}: missing raw quote files: {missing}")
                    bid = decode_bi5(bid_path)
                    ask = decode_bi5(ask_path)
                    if bid.keys() != ask.keys():
                        raise ValueError(f"{day}: BID/ASK timestamps do not match")
                    row_hash = hashlib.sha256()
                    for seconds in sorted(bid):
                        bo, bh, bl, bc = bid[seconds]
                        ao, ah, al, ac = ask[seconds]
                        spread = ao - bo
                        if (
                            min(bl, al) <= 0
                            or bh < max(bo, bc)
                            or bl > min(bo, bc)
                            or ah < max(ao, ac)
                            or al > min(ao, ac)
                            or spread < -1e-9
                            or ac < bc - 1e-9
                        ):
                            raise ValueError(f"{day} {seconds}: invalid/crossed BID/ASK OHLC")
                        timestamp = (
                            datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
                            + timedelta(seconds=seconds)
                        ).isoformat()
                        values = [
                            timestamp, day, bo, bh, bl, bc, ao, ah, al, ac, spread
                        ]
                        writer.writerow(values)
                        row_hash.update(
                            json.dumps(values, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                        )
                        row_hash.update(b"\n")
                    sessions.append({
                        "date": day,
                        "rows": ROWS_PER_DAY,
                        "canonical_quote_sha256": row_hash.hexdigest(),
                        "bid_bi5_sha256": sha256_file(bid_path),
                        "ask_bi5_sha256": sha256_file(ask_path),
                    })
                    total_rows += ROWS_PER_DAY

    manifest = {
        "manifest_version": 1,
        "dataset_id": calendar.get("dataset_id", "V16-ORIGINAL-161-FULL-DAY-RECONSTRUCTION"),
        "source": "Dukascopy XAUUSD BI5 BID/ASK historical candles",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "calendar_manifest": calendar_path.name,
        "calendar_rule_match": calendar.get("calendar_rule_match"),
        "calendar_parity_status": calendar.get("calendar_parity_status", "UNVERIFIED"),
        "exact_original_date_list_preserved": calendar.get("exact_original_date_list_preserved", False),
        "included_sessions": len(dates),
        "rows_per_session": ROWS_PER_DAY,
        "total_rows": total_rows,
        "first_timestamp_utc": f"{dates[0]}T00:00:00+00:00",
        "last_timestamp_utc": f"{dates[-1]}T23:59:00+00:00",
        "dataset_file": dataset.name,
        "dataset_file_bytes": dataset.stat().st_size,
        "dataset_file_sha256": sha256_file(dataset),
        "entry_window_utc": {"start_inclusive": "01:00:00", "end_exclusive": "20:00:00"},
        "execution_window_utc": "Full day 00:00–23:59; original notebook retained full-day bars for same-day exits",
        "provenance_caveat": "Current BI5 recovery cannot prove byte-for-byte identity with the original Colab download or point-in-time vendor availability in 2025/2026. It reconstructs the original calendar and full-day coverage from the same historical source.",
        "sessions": sessions,
    }
    (output / "full_day_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "included_sessions": len(dates),
        "rows": total_rows,
        "dataset_sha256": manifest["dataset_file_sha256"],
        "manifest": str(output / "full_day_manifest.json"),
    }, indent=2))
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--calendar-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/v16_full_day"))
    parser.add_argument("--dataset-name", default=None)
    args = parser.parse_args()
    build_full_day_dataset(args.cache, args.calendar_manifest, args.output, args.dataset_name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
