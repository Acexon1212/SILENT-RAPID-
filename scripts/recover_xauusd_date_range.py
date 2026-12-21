#!/usr/bin/env python3
"""Bounded recovery of raw Dukascopy XAUUSD BI5 files over an explicit date range.

Use narrow date windows for targeted retries when the primary source is flaky.
"""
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


def fetch_one(day: date, side: str, cache: Path, attempts: int, timeout: tuple[int, int]) -> tuple:
    import requests

    date_text = day.isoformat()
    target = cache / f"{date_text}_{side}.bi5"
    url = source_url(day, side)
    sidecar = target.with_suffix(target.suffix + ".meta.json")

    def result(status, count=None, fetched_at=None, headers=None, file_hash=None):
        headers = headers or {}
        return (
            date_text, side, status, count, url, fetched_at,
            headers.get("Date"), headers.get("Last-Modified"),
            headers.get("ETag"), headers.get("Content-Length"),
            headers.get("Content-Type"), file_hash,
        )

    if target.exists():
        try:
            count = validate_bi5(target.read_bytes())
            prior = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
            return result(
                "CACHED", count,
                prior.get("retrieved_at_utc"),
                {
                    "Date": prior.get("http_date"),
                    "Last-Modified": prior.get("last_modified"),
                    "ETag": prior.get("etag"),
                    "Content-Length": prior.get("content_length"),
                    "Content-Type": prior.get("content_type"),
                },
                prior.get("file_sha256") or hashlib.sha256(target.read_bytes()).hexdigest(),
            )
        except (ValueError, lzma.LZMAError, OSError, json.JSONDecodeError):
            target.unlink(missing_ok=True)
            sidecar.unlink(missing_ok=True)

    last_status = "UNKNOWN"
    last_fetched_at = None
    last_headers = {}
    for attempt in range(attempts):
        try:
            response = requests.get(
                url,
                headers={"User-Agent": "SILENT-RAPID-research/1.0"},
                timeout=timeout,
            )
            last_fetched_at = datetime.now(timezone.utc).isoformat()
            last_headers = response.headers
            if response.status_code == 404:
                return result("HTTP_404", None, last_fetched_at, last_headers)
            if response.status_code != 200:
                last_status = f"HTTP_{response.status_code}"
            else:
                count = validate_bi5(response.content)
                temp = target.with_suffix(".bi5.tmp")
                temp.write_bytes(response.content)
                os.replace(temp, target)
                file_hash = hashlib.sha256(response.content).hexdigest()
                metadata = {
                    "date": date_text,
                    "side": side,
                    "url": url,
                    "retrieved_at_utc": last_fetched_at,
                    "http_date": response.headers.get("Date"),
                    "last_modified": response.headers.get("Last-Modified"),
                    "etag": response.headers.get("ETag"),
                    "content_length": response.headers.get("Content-Length"),
                    "content_type": response.headers.get("Content-Type"),
                    "record_count": count,
                    "file_sha256": file_hash,
                    "availability_caveat": "HTTP Last-Modified/Date headers are transport metadata, not proof of historical publication time.",
                }
                sidecar.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
                return result("DOWNLOADED", count, last_fetched_at, response.headers, file_hash)
        except requests.RequestException as exc:
            last_status = type(exc).__name__
            last_fetched_at = datetime.now(timezone.utc).isoformat()
            last_headers = {}
        except (ValueError, lzma.LZMAError, OSError) as exc:
            last_status = f"INVALID_{type(exc).__name__}"
            last_fetched_at = datetime.now(timezone.utc).isoformat()
            last_headers = {}
        if attempt + 1 < attempts:
            time.sleep(min(8, 2**attempt) + random.random())
    return result(last_status, None, last_fetched_at, last_headers)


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

    status_fields = [
        "Date", "Side", "Status", "Records", "URL", "RetrievedAtUTC",
        "HTTPDate", "LastModified", "ETag", "ContentLength", "ContentType", "FileSHA256",
    ]
    with (output / "download_status.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(status_fields)
        writer.writerows(statuses)

    by_date = {}
    for row in statuses:
        day, side, status, records = row[:4]
        by_date.setdefault(day, {})[side] = {
            "status": status, "records": records, "url": row[4],
            "retrieved_at": row[5], "http_date": row[6],
            "last_modified": row[7], "etag": row[8],
            "content_length": row[9], "content_type": row[10],
            "sha256": row[11],
        }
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
            "bid_sha256": bid.get("sha256"),
            "ask_sha256": ask.get("sha256"),
            "bid_retrieved_at_utc": bid.get("retrieved_at"),
            "ask_retrieved_at_utc": ask.get("retrieved_at"),
            "bid_http_date": bid.get("http_date"),
            "ask_http_date": ask.get("http_date"),
            "bid_last_modified": bid.get("last_modified"),
            "ask_last_modified": ask.get("last_modified"),
            "bid_etag": bid.get("etag"),
            "ask_etag": ask.get("etag"),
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
            f"{side}_{status}": sum(1 for row in statuses if row[1] == side and row[2] == status)
            for side in SIDES for status in sorted({x[2] for x in statuses if x[1] == side})
        },
        "dates_with_both_valid_raw_files": len(available),
        "dates_with_both_valid_raw_files_list": available,
        "cache_file_count": len(list(cache.glob("*.bi5"))),
        "sidecar_metadata_count": len(list(cache.glob("*.bi5.meta.json"))),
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
        for path in sorted(cache.glob("*.bi5.meta.json")):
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
