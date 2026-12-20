"""Export broker-specific historical Bid/Ask ticks from an MT5 terminal.

Windows desktop + MetaTrader 5 Python package required. This script only reads
history; it contains no trading or order-send calls.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Dates must use YYYY-MM-DD") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", required=True, help="Exact broker symbol, e.g. XAUUSD or GOLD")
    parser.add_argument("--from-date", required=True, type=_parse_date, help="First UTC date, inclusive")
    parser.add_argument("--to-date", required=True, type=_parse_date, help="Last UTC date, inclusive")
    parser.add_argument("--output", default="broker_ticks.csv")
    args = parser.parse_args()

    if args.to_date < args.from_date:
        parser.error("--to-date must not be earlier than --from-date")

    try:
        import MetaTrader5 as mt5
    except ImportError as exc:
        raise SystemExit(
            "MetaTrader5 Python package is missing. Install it in the Windows "
            "Python environment connected to your MT5 desktop terminal."
        ) from exc

    if not mt5.initialize():
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")

    output = Path(args.output)
    total = 0
    empty_days = 0
    previous_time = 0

    try:
        info = mt5.symbol_info(args.symbol)
        if info is None:
            raise SystemExit(
                f"Broker symbol {args.symbol!r} was not found. "
                "Check the exact symbol name in Market Watch."
            )
        if not info.visible and not mt5.symbol_select(args.symbol, True):
            raise SystemExit(f"Could not select {args.symbol}: {mt5.last_error()}")

        with output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["time_msc", "bid", "ask", "last", "volume", "flags"])

            current = args.from_date
            while current <= args.to_date:
                next_day = current + timedelta(days=1)
                start = datetime.combine(current, time.min, tzinfo=timezone.utc)
                end = datetime.combine(next_day, time.min, tzinfo=timezone.utc) - timedelta(milliseconds=1)
                ticks = mt5.copy_ticks_range(
                    args.symbol, start, end, mt5.COPY_TICKS_ALL
                )
                if ticks is None:
                    raise SystemExit(
                        f"MT5 tick request failed for {current.isoformat()}: "
                        f"{mt5.last_error()}"
                    )
                if len(ticks) == 0:
                    empty_days += 1
                    print(f"{current.isoformat()} UTC: no ticks returned")
                    current = next_day
                    continue

                day_count = 0
                for tick in ticks:
                    timestamp = int(tick["time_msc"])
                    bid = float(tick["bid"])
                    ask = float(tick["ask"])
                    if timestamp <= 0 or bid <= 0 or ask <= 0 or ask < bid:
                        raise SystemExit(
                            f"Invalid Bid/Ask tick returned by MT5 on "
                            f"{current.isoformat()}; export stopped without "
                            "silently dropping the quote."
                        )
                    if timestamp < previous_time:
                        raise SystemExit(
                            "MT5 returned out-of-order ticks across the export; "
                            "export stopped rather than sorting and hiding the issue."
                        )
                    writer.writerow([
                        timestamp, bid, ask, float(tick["last"]),
                        float(tick["volume"]), int(tick["flags"]),
                    ])
                    previous_time = timestamp
                    day_count += 1

                total += day_count
                print(f"{current.isoformat()} UTC: {day_count:,} valid ticks")
                current = next_day

    finally:
        mt5.shutdown()

    print(f"Export complete: {total:,} valid ticks -> {output}")
    print(f"Days with no returned ticks: {empty_days}")
    print("Timestamps are UTC milliseconds; quote source is the connected broker.")
    print("No synthetic ticks were created and no orders were sent.")


if __name__ == "__main__":
    main()
