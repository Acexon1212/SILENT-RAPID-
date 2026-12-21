#!/usr/bin/env python3
"""Recover and audit Dukascopy XAUUSD 2024 one-minute BID/ASK candles.

Research data only. This script never places or manages trades.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import lzma
import os
import random
import struct
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

BASE_URL = "https://datafeed.dukascopy.com/datafeed/XAUUSD"
SIDES = ("BID", "ASK")
SESSION_START_HOUR = 1
SESSION_END_HOUR = 20  # exclusive; 1,140 one-minute bars


def decode_bi5(raw: bytes) -> np.ndarray:
    payload = lzma.decompress(raw)
    if not payload or len(payload) % 24:
        raise ValueError("invalid BI5 payload length")
    rows = np.frombuffer(payload, dtype=">u4").reshape(-1, 6)
    seconds = rows[:, 0].astype(np.int64)
    if (
        len(seconds) == 0
        or np.any(seconds >= 86400)
        or np.any(seconds % 60 != 0)
        or np.any(np.diff(seconds) <= 0)
    ):
        raise ValueError("invalid or unordered minute timestamps")
    return rows


def url_for(day: dt.date, side: str) -> str:
    return (
        f"{BASE_URL}/{day.year}/{day.month - 1:02d}/{day.day:02d}/"
        f"{side}_candles_min_1.bi5"
    )


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def fetch_one(day: dt.date, side: str, cache: Path, attempts: int, timeout: tuple[int, int]) -> tuple:
    date_text = day.isoformat()
    target = cache / f"{date_text}_{side}.bi5"
    sidecar = target.with_suffix(target.suffix + ".meta.json")
    url = url_for(day, side)

    def result(status, fetched_at=None, headers=None, file_hash=None):
        headers = headers or {}
        return (
            date_text, side, status, url, fetched_at,
            headers.get("Date"), headers.get("Last-Modified"),
            headers.get("ETag"), headers.get("Content-Length"),
            headers.get("Content-Type"), file_hash,
        )

    if target.exists():
        try:
            raw = target.read_bytes()
            decode_bi5(raw)
            prior = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
            return result(
                "CACHED",
                prior.get("retrieved_at_utc"),
                {
                    "Date": prior.get("http_date"),
                    "Last-Modified": prior.get("last_modified"),
                    "ETag": prior.get("etag"),
                    "Content-Length": prior.get("content_length"),
                    "Content-Type": prior.get("content_type"),
                },
                prior.get("file_sha256") or sha256_bytes(raw),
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
            last_fetched_at = dt.datetime.now(dt.timezone.utc).isoformat()
            last_headers = response.headers
            if response.status_code == 404:
                return result("HTTP_404", last_fetched_at, last_headers)
            if response.status_code != 200:
                last_status = f"HTTP_{response.status_code}"
            else:
                raw = response.content
                decode_bi5(raw)
                temp = target.with_suffix(".bi5.tmp")
                temp.write_bytes(raw)
                os.replace(temp, target)
                file_hash = sha256_bytes(raw)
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
                    "file_sha256": file_hash,
                    "availability_caveat": "HTTP Date/Last-Modified are transport metadata, not proof of historical publication time.",
                }
                sidecar.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
                return result("DOWNLOADED", last_fetched_at, response.headers, file_hash)
        except requests.RequestException as exc:
            last_status = type(exc).__name__
            last_fetched_at = dt.datetime.now(dt.timezone.utc).isoformat()
            last_headers = {}
        except (ValueError, lzma.LZMAError, OSError) as exc:
            last_status = f"INVALID_{type(exc).__name__}"
            last_fetched_at = dt.datetime.now(dt.timezone.utc).isoformat()
            last_headers = {}
        if attempt + 1 < attempts:
            time.sleep(min(30, 2**attempt) + random.random())
    return result(last_status, last_fetched_at, last_headers)


def read_side(day: dt.date, side: str, cache: Path) -> pd.DataFrame | None:
    path = cache / f"{day.isoformat()}_{side}.bi5"
    if not path.exists():
        return None
    rows = decode_bi5(path.read_bytes())
    times = pd.Timestamp(day, tz="UTC") + pd.to_timedelta(
        rows[:, 0].astype(np.int64), unit="s"
    )
    return pd.DataFrame(
        {
            f"{side}_open": rows[:, 1].astype(float) / 1000,
            f"{side}_close": rows[:, 2].astype(float) / 1000,
            f"{side}_low": rows[:, 3].astype(float) / 1000,
            f"{side}_high": rows[:, 4].astype(float) / 1000,
        },
        index=times,
    )


def audit_day(day: dt.date, cache: Path) -> tuple[dict, pd.DataFrame | None]:
    result: dict[str, object] = {
        "Date": day.isoformat(),
        "Status": "UNKNOWN",
        "BIDRawSHA256": None,
        "ASKRawSHA256": None,
    }
    for side in SIDES:
        raw_path = cache / f"{day.isoformat()}_{side}.bi5"
        if raw_path.exists():
            result[f"{side}RawSHA256"] = sha256_bytes(raw_path.read_bytes())
    try:
        bid = read_side(day, "BID", cache)
        ask = read_side(day, "ASK", cache)
        if bid is None or ask is None:
            result["Status"] = "MISSING_DOWNLOAD"
            return result, None
        if bid.index.has_duplicates or ask.index.has_duplicates:
            result["Status"] = "DUPLICATE_TIME"
            return result, None

        joined = bid.join(ask, how="inner").sort_index()
        result["FullBars"] = len(joined)
        joined["Spread"] = joined["ASK_open"] - joined["BID_open"]
        session = joined[
            (joined.index.hour >= SESSION_START_HOUR)
            & (joined.index.hour < SESSION_END_HOUR)
        ].copy()
        result["SessionBars"] = len(session)
        if len(session) != 1140:
            result["Status"] = "INCOMPLETE_SESSION"
            return result, None
        gaps = session.index.to_series().diff().dropna()
        if not gaps.eq(pd.Timedelta(minutes=1)).all():
            result["Status"] = "TIME_GAP"
            return result, None

        values = session.to_numpy(dtype=float)
        valid = bool(np.isfinite(values).all())
        for side in SIDES:
            o, h, low, close = (
                session[f"{side}_{field}"]
                for field in ("open", "high", "low", "close")
            )
            valid = valid and bool(
                (
                    (h >= np.maximum(o, close))
                    & (low <= np.minimum(o, close))
                    & (low > 0)
                ).all()
            )
        valid = valid and bool(
            (
                (session["Spread"] >= -1e-9)
                & (session["ASK_close"] >= session["BID_close"] - 1e-9)
            ).all()
        )
        if not valid:
            result["Status"] = "INVALID_QUOTES"
            return result, None

        active = (session["BID_high"] > session["BID_low"]) | (
            session["ASK_high"] > session["ASK_low"]
        )
        result["ActiveMinutes"] = int(active.sum())
        result["MedianSpread"] = float(session["Spread"].median())
        result["Range"] = float(
            session["BID_high"].max() - session["BID_low"].min()
        )
        if not active.any():
            result["Status"] = "INACTIVE"
            return result, None
        result["Status"] = "INCLUDED"
        return result, session
    except (ValueError, OSError, lzma.LZMAError, KeyError) as exc:
        result["Status"] = f"ERROR_{type(exc).__name__}"
        return result, None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--attempts", type=int, default=5)
    parser.add_argument("--connect-timeout", type=int, default=5)
    parser.add_argument("--read-timeout", type=int, default=15)
    parser.add_argument("--cache", default="artifacts/bi5_cache")
    parser.add_argument("--output", default="artifacts/v161")
    parser.add_argument("--only-dates-json", type=Path, help="Optional JSON manifest with a dates array to limit recovery to specific dates")
    parser.add_argument("--require-included-count", type=int, default=None, help="Fail unless this many dates pass the full session audit")
    args = parser.parse_args()
    if args.year < 2003 or args.workers < 1 or args.workers > 4 or args.attempts < 1 or args.attempts > 5 or args.connect_timeout < 1 or args.read_timeout < 1:
        parser.error("year must be >=2003 and workers must be 1..4")

    cache = Path(args.cache)
    output = Path(args.output)
    cache.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    weekdays = [
        dt.date(args.year, 1, 1) + dt.timedelta(days=i)
        for i in range((dt.date(args.year, 12, 31) - dt.date(args.year, 1, 1)).days + 1)
        if (dt.date(args.year, 1, 1) + dt.timedelta(days=i)).weekday() < 5
    ]
    # Keep all weekdays, including inactive holidays, to match V16's 262-day denominator.
    if args.only_dates_json:
        import json
        requested = json.loads(args.only_dates_json.read_text(encoding="utf-8"))
        raw_dates = requested.get("missing_original_included_dates", requested.get("dates", []))
        selected = [dt.date.fromisoformat(value) for value in raw_dates]
        if not selected or any(day not in weekdays for day in selected):
            parser.error("only-dates manifest must contain valid weekdays within the requested year")
        weekdays = sorted(set(selected))
        expected = requested.get("expected_dates")
        if expected is not None and len(weekdays) != int(expected):
            parser.error(f"manifest expected {expected} dates, found {len(weekdays)}")

    jobs = [(day, side) for day in weekdays for side in SIDES]
    statuses: list[tuple] = []
    print(f"Year {args.year}: {len(weekdays)} expected weekdays; {len(jobs)} BID/ASK files")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        timeout = (args.connect_timeout, args.read_timeout)
        futures = [pool.submit(fetch_one, day, side, cache, args.attempts, timeout) for day, side in jobs]
        for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
            statuses.append(future.result())
            if index % 20 == 0 or index == len(futures):
                print(f"Download progress: {index}/{len(futures)}")

    status_df = pd.DataFrame(statuses, columns=[
        "Date", "Side", "DownloadStatus", "URL", "RetrievedAtUTC",
        "HTTPDate", "LastModified", "ETag", "ContentLength", "ContentType", "FileSHA256",
    ])
    status_df.to_csv(output / "download_status.csv", index=False)

    audits: list[dict] = []
    frames: list[pd.DataFrame] = []
    for index, day in enumerate(weekdays, 1):
        audit, frame = audit_day(day, cache)
        audits.append(audit)
        if frame is not None:
            frame.insert(0, "Date", day.isoformat())
            frames.append(frame)
        if index % 25 == 0 or index == len(weekdays):
            print(f"Validation progress: {index}/{len(weekdays)}")

    audit_df = pd.DataFrame(audits)
    audit_df.to_csv(output / "data_quality_audit.csv", index=False)
    if frames:
        combined = pd.concat(frames).sort_index()
        combined.to_csv(output / "xauusd_2024_m1_bid_ask_included.csv.gz", compression="gzip")
    else:
        combined = pd.DataFrame()

    summary = audit_df["Status"].value_counts().rename_axis("Status").reset_index(name="Days")
    summary.to_csv(output / "coverage_summary.csv", index=False)
    included = int((audit_df["Status"] == "INCLUDED").sum())
    print("\nDATA COVERAGE")
    print(summary.to_string(index=False))
    print(f"Included: {included}/{len(weekdays)} ({included / len(weekdays) * 100:.2f}%)")
    print(f"Validated one-minute rows: {len(combined)}")
    print("No strategy parameters or trading rules were changed.")
    print("This stage audits/rebuilds data only; it does not claim strategy profitability.")

    raw_hashes = {
        path.name: sha256_bytes(path.read_bytes())
        for path in sorted(cache.glob("*.bi5"))
    }
    recovery_manifest = {
        "source": "Dukascopy historical XAUUSD BID/ASK BI5",
        "source_url_pattern": f"{BASE_URL}/YYYY/MM/DD/{{BID|ASK}}_candles_min_1.bi5",
        "year": args.year,
        "requested_dates": len(weekdays),
        "requested_date_list": [day.isoformat() for day in weekdays],
        "included_dates": included,
        "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "raw_file_sha256": raw_hashes,
        "included_dataset_sha256": sha256_bytes((output / "xauusd_2024_m1_bid_ask_included.csv.gz").read_bytes())
        if (output / "xauusd_2024_m1_bid_ask_included.csv.gz").exists() else None,
        "timestamp_semantics": "BI5 seconds since midnight UTC; minute cadence validated by decoder and session audit.",
        "http_metadata_caveat": "HTTP Date and Last-Modified headers describe transport/object metadata and do not prove historical market-data publication time.",
        "exact_original_notebook_quote_hashes_preserved": False,
    }
    (output / "recovery_manifest.json").write_text(
        json.dumps(recovery_manifest, indent=2) + "\\n", encoding="utf-8"
    )

    archive = output / "v161_recovery_artifacts.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in output.iterdir():
            if path.is_file() and path.name != archive.name:
                zf.write(path, path.name)
        for path in cache.glob("*.bi5"):
            zf.write(path, f"bi5_cache/{path.name}")
        for path in cache.glob("*.bi5.meta.json"):
            zf.write(path, f"bi5_cache/{path.name}")
    if args.require_included_count is not None and included != args.require_included_count:
        print(f"RECOVERY INCOMPLETE: expected {args.require_included_count} included dates, got {included}")
        return 3
    return 0 if included > 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
