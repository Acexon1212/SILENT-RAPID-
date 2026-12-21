#!/usr/bin/env python3
"""Recover a clearly labelled XAUUSD BID/ASK M1 reference dataset from public tick mirrors.

The mirrors redistribute Dukascopy-origin ticks. This is a fallback for an
unavailable BI5 endpoint, not an independent market-data source and not exact
identity with the original notebook's minute candles.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

BASE_2025 = "https://raw.githubusercontent.com/Touhid-HZ/xauusd-tick-data-2025/main"
BASE_2026 = "https://raw.githubusercontent.com/Touhid-HZ/xauusd-tick-data-2026/main"
INACTIVE_EXPECTED = {"2025-12-25", "2026-01-01", "2026-04-03"}
PRICE_COLUMNS = [
    "BID_open", "BID_high", "BID_low", "BID_close",
    "ASK_open", "ASK_high", "ASK_low", "ASK_close",
]
OUTPUT_FIELDS = ["", "Date", *PRICE_COLUMNS, "Spread"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_json(url: str) -> dict:
    response = requests.get(url, timeout=(10, 60))
    response.raise_for_status()
    return response.json()


def download_file(url: str, path: Path, expected_bytes: int | None = None) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and (expected_bytes is None or path.stat().st_size == expected_bytes):
        return {"url": url, "bytes": path.stat().st_size, "sha256": sha256_file(path), "cached": True}
    last_error = None
    for attempt in range(5):
        temporary = path.with_suffix(path.suffix + ".part")
        try:
            digest = hashlib.sha256()
            size = 0
            with requests.get(url, stream=True, timeout=(10, 120)) as response:
                response.raise_for_status()
                with temporary.open("wb") as handle:
                    for block in response.iter_content(1024 * 1024):
                        if block:
                            handle.write(block)
                            digest.update(block)
                            size += len(block)
            if expected_bytes is not None and size != expected_bytes:
                raise ValueError(f"size mismatch: expected {expected_bytes}, received {size}")
            temporary.replace(path)
            return {"url": url, "bytes": size, "sha256": digest.hexdigest(), "cached": False}
        except (requests.RequestException, OSError, ValueError) as exc:
            last_error = exc
            temporary.unlink(missing_ok=True)
            if attempt < 4:
                time.sleep(min(30, 2 ** attempt))
    raise RuntimeError(f"Unable to download {url}: {last_error}")


def aggregate_tick_file(path: Path, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    parts = []
    last_timestamp = None
    rows_seen = 0
    for chunk in pd.read_csv(path, compression="gzip", chunksize=750_000):
        required = {"timestamp", "ask", "bid"}
        if not required.issubset(chunk.columns):
            raise ValueError(f"{path}: missing tick columns {sorted(required - set(chunk.columns))}")
        stamps = pd.to_datetime(
            chunk["timestamp"], format="%Y-%m-%d %H:%M:%S.%f", utc=True, errors="raise"
        )
        if not stamps.is_monotonic_increasing:
            raise ValueError(f"{path}: timestamps are not ordered within a chunk")
        if last_timestamp is not None and stamps.iloc[0] < last_timestamp:
            raise ValueError(f"{path}: timestamps move backwards across chunks")
        last_timestamp = stamps.iloc[-1]
        bid = pd.to_numeric(chunk["bid"], errors="raise")
        ask = pd.to_numeric(chunk["ask"], errors="raise")
        if not (ask >= bid).all() or not (bid > 0).all() or not (ask > 0).all():
            raise ValueError(f"{path}: crossed or non-positive quote")
        keep = (stamps >= start) & (stamps < end)
        if not keep.any():
            rows_seen += len(chunk)
            continue
        frame = pd.DataFrame({
            "Time": stamps.loc[keep].dt.floor("min").to_numpy(),
            "bid": bid.loc[keep].to_numpy(),
            "ask": ask.loc[keep].to_numpy(),
        })
        grouped = frame.groupby("Time", sort=True).agg(
            BID_open=("bid", "first"), BID_high=("bid", "max"),
            BID_low=("bid", "min"), BID_close=("bid", "last"),
            ASK_open=("ask", "first"), ASK_high=("ask", "max"),
            ASK_low=("ask", "min"), ASK_close=("ask", "last"),
        )
        parts.append(grouped)
        rows_seen += len(chunk)
    if not parts:
        return pd.DataFrame(columns=PRICE_COLUMNS, index=pd.DatetimeIndex([], name="Time"))
    # Re-aggregate chunk-edge minutes so a minute split between chunks is exact.
    combined = pd.concat(parts).sort_index(kind="stable")
    combined = combined.groupby(level=0, sort=True).agg({
        "BID_open": "first", "BID_high": "max", "BID_low": "min", "BID_close": "last",
        "ASK_open": "first", "ASK_high": "max", "ASK_low": "min", "ASK_close": "last",
    })
    combined.index.name = "Time"
    combined.attrs["tick_rows_seen"] = rows_seen
    return combined


def build_dataset(start_date: date, end_date: date, output: Path, cache: Path) -> dict:
    if end_date < start_date:
        raise ValueError("end date precedes start date")
    start = pd.Timestamp(start_date, tz="UTC")
    end = pd.Timestamp(end_date + timedelta(days=1), tz="UTC")
    manifest_2025 = fetch_json(f"{BASE_2025}/DATA_STATUS.json")
    manifest_2026 = fetch_json(f"{BASE_2026}/DATA_STATUS.json")
    for manifest in (manifest_2025, manifest_2026):
        if manifest.get("instrument") != "XAUUSD (Spot Gold / US Dollar, OTC)":
            raise ValueError("Unexpected source instrument")
        if "Dukascopy" not in manifest.get("source", ""):
            raise ValueError("Unexpected source provenance")

    sources = []
    # Three final 2025 weeks include Dec 22 as a carry-forward seed for Dec 23.
    for week in (51, 52, 53):
        name = f"XAUUSD_2025_w{week:02d}.csv.gz"
        url = f"{BASE_2025}/data/tick/{name}"
        path = cache / "2025" / name
        metadata = download_file(url, path)
        metadata.update({"year": 2025, "week": week})
        sources.append((path, metadata))

    for item in manifest_2026.get("files", []):
        week_start = pd.Timestamp(item["date_from"], tz="UTC")
        week_end = pd.Timestamp(item["date_to_exclusive"], tz="UTC")
        if week_end <= start or week_start >= end:
            continue
        name = item["file"]
        url = f"{BASE_2026}/data/tick/{name}"
        path = cache / "2026" / name
        metadata = download_file(url, path, int(item["compressed_bytes"]))
        metadata.update({"year": 2026, "week": int(item["week"])})
        sources.append((path, metadata))

    # 2025 week 51 is used only as a prior-quote seed; keep the requested start
    # date filter when aggregating so no earlier session enters the dataset.
    aggregate_start = start - pd.Timedelta(days=1)
    aggregates = []
    for index, (path, metadata) in enumerate(sources, 1):
        frame = aggregate_tick_file(path, aggregate_start, end)
        if not frame.empty:
            aggregates.append(frame)
        print(f"Processed mirror file {index}/{len(sources)}: {path.name}")
    if not aggregates:
        raise RuntimeError("No XAUUSD tick rows were recovered")
    minutes = pd.concat(aggregates).sort_index(kind="stable")
    minutes = minutes.groupby(level=0, sort=True).agg({
        "BID_open": "first", "BID_high": "max", "BID_low": "min", "BID_close": "last",
        "ASK_open": "first", "ASK_high": "max", "ASK_low": "min", "ASK_close": "last",
    })
    if minutes.index.has_duplicates or not minutes.index.is_monotonic_increasing:
        raise ValueError("Aggregated minute timestamps are not unique and increasing")

    output.mkdir(parents=True, exist_ok=True)
    dataset = output / "xauusd_tick_mirror_m1_full_day.csv.gz"
    daily_audit = []
    included = []
    prior_rows = minutes.loc[minutes.index < start]
    prior_bid = float(prior_rows.iloc[-1]["BID_close"]) if not prior_rows.empty else None
    prior_ask = float(prior_rows.iloc[-1]["ASK_close"]) if not prior_rows.empty else None
    day = start_date
    with dataset.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
            import io
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as text:
                writer = csv.writer(text)
                writer.writerow(OUTPUT_FIELDS)
                while day <= end_date:
                    day_start = pd.Timestamp(day, tz="UTC")
                    day_end = day_start + pd.Timedelta(days=1)
                    actual = minutes.loc[(minutes.index >= day_start) & (minutes.index < day_end)]
                    session_index = pd.date_range(
                        day_start + pd.Timedelta(hours=8), periods=600, freq="min"
                    )
                    session_rows = int(actual.index.isin(session_index).sum())
                    active_minutes = int((
                        (actual["BID_high"] > actual["BID_low"])
                        | (actual["ASK_high"] > actual["ASK_low"])
                    ).sum()) if not actual.empty else 0
                    if day.isoformat() in INACTIVE_EXPECTED and session_rows == 0:
                        status = "INACTIVE"
                    elif session_rows != 600:
                        status = "INCOMPLETE_08_18_SESSION"
                    elif active_minutes == 0:
                        status = "INACTIVE"
                    else:
                        status = "INCLUDED"

                    daily_audit.append({
                        "date": day.isoformat(),
                        "actual_tick_minutes_08_18": session_rows,
                        "active_tick_minutes": active_minutes,
                        "status": status,
                    })
                    if status != "INCLUDED":
                        # Preserve a late/partial-day quote (for example the
                        # New Year's reopen) as the next day's causal seed.
                        if not actual.empty:
                            prior_bid = float(actual.iloc[-1]["BID_close"])
                            prior_ask = float(actual.iloc[-1]["ASK_close"])
                    if status == "INCLUDED":
                        full_index = pd.date_range(day_start, periods=1440, freq="min")
                        full = actual.reindex(full_index)
                        missing_mask = full["BID_open"].isna()
                        synthetic_count = int(missing_mask.sum())
                        if prior_bid is None or prior_ask is None:
                            raise ValueError(f"{day}: no prior quote available; refusing future-price backfill")
                        for row_index in range(len(full)):
                            if pd.isna(full.iloc[row_index]["BID_open"]):
                                for column in PRICE_COLUMNS[:4]:
                                    full.iat[row_index, full.columns.get_loc(column)] = prior_bid
                                for column in PRICE_COLUMNS[4:]:
                                    full.iat[row_index, full.columns.get_loc(column)] = prior_ask
                            else:
                                prior_bid = float(full.iloc[row_index]["BID_close"])
                                prior_ask = float(full.iloc[row_index]["ASK_close"])
                        # Spread is the opening executable quote spread, matching
                        # the existing BI5 full-day builder's convention.
                        spread = full["ASK_open"] - full["BID_open"]
                        if (spread < -1e-9).any():
                            raise ValueError(f"{day}: negative spread after reconstruction")
                        for timestamp, row in full.iterrows():
                            values = [
                                timestamp.isoformat(), day.isoformat(),
                                *[float(row[column]) for column in PRICE_COLUMNS],
                                float(spread.loc[timestamp]),
                            ]
                            writer.writerow(values)
                        included.append({
                            "date": day.isoformat(),
                            "rows": 1440,
                            "actual_tick_minutes_08_18": session_rows,
                            "synthetic_full_day_minutes": synthetic_count,
                        })
                    day += timedelta(days=1)

    complete_sessions = len(included)
    inactive_dates = [row["date"] for row in daily_audit if row["status"] == "INACTIVE"]
    calendar_match = (
        complete_sessions == 245
        and set(inactive_dates) == INACTIVE_EXPECTED
        and bool(included)
        and included[0]["date"] == "2025-12-23"
        and included[-1]["date"] == "2026-12-18"
    )
    manifest = {
        "dataset_id": "XAUUSD-TICK-MIRROR-M1-REFERENCE",
        "classification": "PARTIAL_REFERENCE_ONLY" if not calendar_match else "RULE_COUNT_MATCH_DATE_LIST_UNVERIFIED",
        "source": "Touhid-HZ XAUUSD tick-data mirrors; underlying quotes are from Dukascopy Bank SA public feed",
        "source_repositories": [
            "https://github.com/Touhid-HZ/xauusd-tick-data-2025",
            "https://github.com/Touhid-HZ/xauusd-tick-data-2026",
        ],
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested_range": {"start_inclusive": start_date.isoformat(), "end_inclusive": end_date.isoformat()},
        "source_coverage_2026": manifest_2026.get("coverage"),
        "source_coverage_2025": manifest_2025.get("coverage"),
        "source_files": [metadata for _, metadata in sources],
        "included_sessions": complete_sessions,
        "inactive_dates": inactive_dates,
        "expected_sessions": 245,
        "calendar_rule_match": calendar_match,
        "exact_original_date_list_preserved": False,
        "rows_per_session": 1440,
        "total_rows": complete_sessions * 1440,
        "dataset_file": dataset.name,
        "dataset_file_bytes": dataset.stat().st_size,
        "dataset_file_sha256": sha256_file(dataset),
        "synthetic_minutes_are_forward_filled": True,
        "synthetic_minutes_by_session": included,
        "daily_audit": daily_audit,
        "limitations": [
            "The tick mirrors redistribute the same Dukascopy-origin feed; they are not an independent venue.",
            "Tick-to-M1 aggregation cannot prove byte-for-byte parity with the original BI5 candle files.",
            "Missing minutes are forward-filled for full-day continuity and are counted in the manifest.",
            "Only sessions with all 600 actual tick-minute buckets in 08:00–17:59 UTC are included.",
            "The 2026 mirror manifest currently ends 2026-12-04; later requested dates remain unavailable until the mirror updates.",
            "A partial replay is a reference diagnostic only and must not be promoted as exact V13.4 parity or untouched out-of-sample validation.",
        ],
    }
    (output / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    with (output / "daily_audit.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(daily_audit[0]))
        writer.writeheader()
        writer.writerows(daily_audit)
    print(json.dumps({
        "included_sessions": complete_sessions,
        "inactive_dates": inactive_dates,
        "calendar_rule_match": calendar_match,
        "dataset_sha256": manifest["dataset_file_sha256"],
        "dataset": str(dataset),
    }, indent=2))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-date", type=date.fromisoformat, default=date(2025, 12, 23))
    parser.add_argument("--end-date", type=date.fromisoformat, default=date(2026, 12, 18))
    parser.add_argument("--cache", type=Path, default=Path("artifacts/tick_mirror_cache"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/tick_mirror"))
    args = parser.parse_args()
    build_dataset(args.start_date, args.end_date, args.output, args.cache)


if __name__ == "__main__":
    main()
