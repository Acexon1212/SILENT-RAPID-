"""Explain why each generated strategy signal was not eligible under replay controls.

This is a diagnostic only. It does not alter the backtest or relax risk limits.
"""
from __future__ import annotations

import argparse
import csv
from bisect import bisect_right
from datetime import datetime, timedelta, timezone

from silent_rapid.backtest import (
    build_pullback_reclaim_instructions,
    build_sniper_instructions,
)
from silent_rapid.replay import read_ticks
from silent_rapid.sniper_controls import Bar


def read_bars(path: str) -> list[Bar]:
    bars: list[Bar] = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"time_msc", "open", "high", "low", "close"}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"{path} must contain columns: {', '.join(sorted(required))}")
        for row in reader:
            bars.append(Bar(
                time_msc=int(row["time_msc"]),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
            ))
    return bars


def wat_day(time_msc: int) -> str:
    return (datetime.fromtimestamp(time_msc / 1000, timezone.utc)
            + timedelta(hours=1)).date().isoformat()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv")
    parser.add_argument("m5_csv")
    parser.add_argument("m15_csv")
    parser.add_argument("--strategy", choices=("breakout", "pullback_reclaim"), required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--lots", type=float, default=0.01)
    parser.add_argument("--value-per-price-unit-per-lot", type=float, default=100.0)
    parser.add_argument("--opening-fee-per-lot", type=float, default=15.0)
    parser.add_argument("--slippage-per-side", type=float, default=0.02)
    parser.add_argument("--latency-ms", type=int, default=250)
    args = parser.parse_args()

    m5, m15 = read_bars(args.m5_csv), read_bars(args.m15_csv)
    builder = (build_pullback_reclaim_instructions if args.strategy == "pullback_reclaim"
               else build_sniper_instructions)
    signals = builder(m5, m15, lots=args.lots, max_hold_ms=45 * 60 * 1000)
    ticks = list(read_ticks(args.ticks_csv))
    tick_times = [tick.time_msc for tick in ticks]
    available_wat_days = {wat_day(t.time_msc) for t in ticks}
    counts: dict[str, int] = {}
    rows = []
    for signal in signals:
        idx = bisect_right(tick_times, signal.signal_time_msc + args.latency_ms)
        reason = "ELIGIBLE_AT_SIGNAL_CHECK"
        fill_time = ""
        spread = ""
        estimated_risk = ((signal.stop_distance + args.slippage_per_side)
                          * signal.lots * args.value_per_price_unit_per_lot
                          + args.opening_fee_per_lot * signal.lots)
        risk_budget = 10.0 * 0.01
        if wat_day(signal.signal_time_msc) not in available_wat_days:
            reason = "NO_TICK_DATA_FOR_SIGNAL_DAY"
        elif idx >= len(ticks):
            reason = "NO_LATER_QUOTE"
        else:
            tick = ticks[idx]
            fill_time = tick.time_msc
            spread = tick.spread
            if wat_day(tick.time_msc) != wat_day(signal.signal_time_msc):
                reason = "SIGNAL_DAY_BOUNDARY"
            elif tick.time_msc - (signal.signal_time_msc + args.latency_ms) > 2_000:
                reason = "ENTRY_WAIT_TIMEOUT"
            else:
                local = datetime.fromtimestamp(tick.time_msc / 1000, timezone.utc) + timedelta(hours=1)
                minute = local.hour * 60 + local.minute
                if not 13 * 60 <= minute < 17 * 60:
                    reason = "OUTSIDE_WAT_SESSION"
                elif estimated_risk > risk_budget:
                    reason = "RISK_LIMIT"
        counts[reason] = counts.get(reason, 0) + 1
        rows.append([
            signal.signal_time_msc, wat_day(signal.signal_time_msc), signal.side.value,
            signal.strategy, round(signal.stop_distance, 5), signal.lots,
            round(estimated_risk, 4), round(risk_budget, 4),
            round(estimated_risk / risk_budget, 2), fill_time, spread, reason,
        ])

    with open(args.output, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["signal_time_msc", "wat_day", "side", "strategy",
                         "stop_distance", "lots", "estimated_stop_risk_usd",
                         "risk_budget_usd", "risk_budget_multiple",
                         "first_quote_time_msc", "first_quote_spread", "diagnostic_reason"])
        writer.writerows(rows)
    print(f"Strategy: {args.strategy}")
    print(f"Generated signals: {len(signals)}")
    for reason, count in sorted(counts.items()):
        print(f"{reason}: {count}")
    print(f"Diagnostic CSV: {args.output}")
    print("Classification is diagnostic; the authoritative replay remains unchanged.")


if __name__ == "__main__":
    main()
