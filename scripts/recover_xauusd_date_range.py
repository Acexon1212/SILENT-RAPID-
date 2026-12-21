#!/usr/bin/env python3
"""Bounded recovery of raw Dukascopy XAUUSD BI5 files over an explicit date range."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import lzma
import os
import random
import struct
import time
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


BASE_URL = "https://datafeed.dukascopy.com/datafeed/XAUUSD"
SIDES = ("BID", "ASK")


def validate_bi5(raw: bytes) -> int:
    payload = lzma.decompress(raw)
    if not payload or len(payload) % 24:
        raise ValueError("invalid BI5 payload length")
    count = len(payload) // 24
    previous = -1
    for seconds, _open, _close, _low, _high, _volume in struct.iter_unpack(">6I", payload):
        if seconds >= 86400 or seconds % 60 or seconds <= previous:
            raise ValueError("invalid/unordered BI5 minute timestamp")
        previous = seconds
    return count


def source_url(day: date, side: str) -> str:
    return (
        f"{BASE_URL}/{day.year}/{day.month - 1:02d}/{day.day:02d}/"
        f"{side}_candles_min_1.bi5"
    )


def fetch_one(day: date, side: str, cache: Path, attempts: int, timeout: tuple[int, int]) -> tuple[str, str, str, int | None]:
    import requests
    date_text = day.isoformat()
    target = cache / f"{date_text}_{side}.bi5"
    if target.exists():
        try:
            count = validate_bi5(target.read_bytes())
            return date_text, side, "CACHED", count
        except (ValueError, lzma.LZMAError, OSError):
            target.unlink(missing_ok=True)

    last_status = "UNKNOWN"
    for attempt in range(attempts):
        try:
            response = requests.get(
                source_url(day, side),
                headers={"User-Agent": "SILENT-RAPID-research/1.0"},
                timeout=timeout,
            )
            if response.status_code == 404:
                return date_text, side, "HTTP_404", None
            if response.status_code != 200:
                last_status = f"HTTP_{response.status_code}"
            else:
                count = validate_bi5(response.content)
                temp = target.with_suffix(".bi5.tmp")
                temp.write_bytes(response.content)
                os.replace(temp, target)
                return date_text, side, "DOWNLOADED", count
        except requests.RequestException as exc:
            last_status = type(exc).__name__
        except (ValueError, lzma.LZMAError, OSError) as exc:
            last_status = f"INVALID_{type(exc).__name__}"
        if attempt + 1 < attempts:
            time.sleep(min(8, 2**attempt) + random.random())
    return date_text, side, last_status, None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def recover(start: date, end: date, cache: Path, output: Path, workers: int, attempts: int, timeout: tuple[int, int]) -> dict:
    weekdays = []
    day = start
    while day <= end:
        if day.weekday() < 5:
            weekdays.append(day)
        day += timedelta(days=1)
    if not weekdays:
        raise ValueError("date range contains no weekdays")

    cache.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    jobs = [(day, side) for day in weekdays for side in SIDES]
    statuses = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(fetch_one, day, side, cache, attempts, timeout)
            for day, side in jobs
        ]
        for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
            statuses.append(future.result())
            if index % 50 == 0 or index == len(futures):
                print(f"BI5 download progress: {index}/{len(futures)}")

    with (output / "download_status.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Date", "Side", "Status", "Records"])
        writer.writerows(statuses)

    by_date = {}
    for day, side, status, records in statuses:
        by_date.setdefault(day, {})[side] = {"status": status, "records": records}
    daily = []
    for day in sorted(by_date):
        bid = by_date[day].get("BID", {})
        ask = by_date[day].get("ASK", {})
        daily.append({
            "date": day,
            "bid_status": bid.get("status", "MISSING"),
            "ask_status": ask.get("status", "MISSING"),
            "bid_records": bid.get("records"),
            "ask_records": ask.get("records"),
            "both_raw_files_valid": bid.get("records") is not None and ask.get("records") is not None,
        })
    with (output / "daily_status.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(daily[0]))
        writer.writeheader()
        writer.writerows(daily)

    available = [row["date"] for row in daily if row["both_raw_files_valid"]]
    summary = {
        "dataset_id": "V13-ORIGINAL-DEVELOPMENT-RAW-BI5-RECOVERY",
        "source": "Dukascopy XAUUSD historical BID/ASK BI5",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "date_range": {"start_inclusive": start.isoformat(), "end_inclusive": end.isoformat()},
        "weekday_dates_requested": len(weekdays),
        "bid_ask_files_requested": len(jobs),
        "bid_ask_file_status_counts": {
            f"{side}_{status}": sum(1 for d, s, st, _ in statuses if s == side and st == status)
            for side in SIDES for status in sorted({x[2] for x in statuses if x[1] == side})
        },
        "dates_with_both_valid_raw_files": len(available),
        "dates_with_both_valid_raw_files_list": available,
        "cache_file_count": len(list(cache.glob("*.bi5"))),
        "cache_sha256": {
            path.name: sha256(path) for path in sorted(cache.glob("*.bi5"))
        },
        "point_in_time_caveat": "Retrieval time does not establish when the historical data first became available. Recovered files may not be byte-identical to the original Colab download.",
    }
    (output / "recovery_manifest.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    archive = output / "v13_245_raw_bi5_cache.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(cache.glob("*.bi5")):
            zf.write(path, f"bi5_cache/{path.name}")
    print(json.dumps({
        "weekday_dates": len(weekdays),
        "raw_file_pairs_available": len(available),
        "cache_files": summary["cache_file_count"],
        "archive": str(archive),
    }, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-date", type=date.fromisoformat, required=True)
    parser.add_argument("--end-date", type=date.fromisoformat, required=True)
    parser.add_argument("--cache", type=Path, default=Path("artifacts/v13_bi5_cache"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/v13_245_recovery"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--connect-timeout", type=int, default=5)
    parser.add_argument("--read-timeout", type=int, default=12)
    args = parser.parse_args()
    if args.end_date < args.start_date:
        parser.error("end-date must not be earlier than start-date")
    if not 1 <= args.workers <= 4 or not 1 <= args.attempts <= 5:
        parser.error("workers must be 1..4 and attempts 1..5")
    if args.connect_timeout < 1 or args.read_timeout < 1:
        parser.error("timeouts must be positive")
    recover(
        args.start_date, args.end_date, args.cache, args.output,
        args.workers, args.attempts, (args.connect_timeout, args.read_timeout),
    )


if __name__ == "__main__":
    main()
