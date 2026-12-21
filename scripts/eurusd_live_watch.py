"""Scheduled EUR/USD market-data watcher.

Downloads only completed Dukascopy UTC hours, validates BI5 ticks, and writes
an auditable report. This is data monitoring only: it generates no trade
signals, connects to no broker account, and cannot place orders.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import statistics

from silent_rapid.eurusd.archive import download_hour, store_hour
from silent_rapid.eurusd.dukascopy import decode_bi5, validate_ticks


def completed_hours(now: datetime, count: int) -> list[datetime]:
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    if count < 1 or count > 24:
        raise ValueError("count must be between 1 and 24")
    current_hour = now.astimezone(timezone.utc).replace(
        minute=0, second=0, microsecond=0
    )
    return [current_hour - timedelta(hours=offset) for offset in range(count, 0, -1)]


def inspect_hour(hour: datetime, output: Path) -> dict:
    payload = download_hour(hour, instrument="EURUSD")
    archive_record = store_hour(output / "archive", hour, payload, "EURUSD")
    result = {
        "hour_start_utc": hour.isoformat(),
        "archive_status": archive_record["status"],
        "tick_validation": "NOT_RUN",
        "tick_count": 0,
        "gaps_over_60_seconds": None,
        "median_spread_pips": None,
        "min_bid": None,
        "max_ask": None,
        "error": None,
    }
    if payload is None:
        result["tick_validation"] = "MISSING_DATA"
        return result
    if not payload:
        result["tick_validation"] = "INVALID_EMPTY_PAYLOAD"
        result["error"] = "Downloaded payload was empty"
        return result
    try:
        ticks = decode_bi5(payload, hour)
        validation = validate_ticks(ticks)
        spreads = [(tick.ask - tick.bid) / 0.0001 for tick in ticks]
        result.update(
            tick_validation=validation["status"],
            tick_count=validation["tick_count"],
            gaps_over_60_seconds=validation["gaps_over_60_seconds"],
            median_spread_pips=(
                round(statistics.median(spreads), 4) if spreads else None
            ),
            min_bid=min((tick.bid for tick in ticks), default=None),
            max_ask=max((tick.ask for tick in ticks), default=None),
        )
    except (ValueError, OSError) as exc:
        result["tick_validation"] = "INVALID"
        result["error"] = str(exc)
    return result


def run_watch(now: datetime, count: int, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    records = [
        inspect_hour(hour, output)
        for hour in completed_hours(now, count)
    ]
    valid = sum(item["tick_validation"] == "VALIDATED_BASIC" for item in records)
    missing = sum(item["tick_validation"] == "MISSING_DATA" for item in records)
    invalid = sum(
        item["tick_validation"] in {"INVALID", "INVALID_EMPTY_PAYLOAD"}
        for item in records
    )
    report = {
        "programme": "SILENT RAPID EURUSD",
        "mode": "MARKET_DATA_WATCH_ONLY",
        "generated_at_utc": now.astimezone(timezone.utc).isoformat(),
        "instrument": "EURUSD",
        "source": "Dukascopy independent-market proxy data",
        "broker": "TradeWill",
        "broker_connection": "NOT_CONNECTED",
        "trade_execution": "DISABLED",
        "hours_requested": count,
        "hours_validated": valid,
        "hours_missing": missing,
        "hours_invalid": invalid,
        "status": (
            "DATA_CHECK_OK"
            if valid == count
            else "DATA_INCOMPLETE_OR_INVALID"
        ),
        "records": records,
    }
    report_path = output / "eurusd_watch_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hours", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("artifacts/eurusd-watch"))
    args = parser.parse_args()
    report = run_watch(datetime.now(timezone.utc), args.hours, args.output)
    print(json.dumps(report, indent=2))
    return 0 if report["hours_invalid"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
