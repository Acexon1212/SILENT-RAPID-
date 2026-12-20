"""Generate M5/M15 closed-candle signals and replay them against Bid/Ask ticks.

Bar CSV columns: time_msc,open,high,low,close. time_msc is candle CLOSE time.
"""
from __future__ import annotations

import argparse
import csv

from silent_rapid.backtest import (
    PaperConfig, run_pullback_reclaim_backtest, run_sniper_backtest,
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv", help="Chronological Bid/Ask tick CSV")
    parser.add_argument("m5_csv", help="Completed M5 OHLC CSV")
    parser.add_argument("m15_csv", help="Completed M15 OHLC CSV")
    parser.add_argument("--value-per-price-unit-per-lot", type=float, required=True)
    parser.add_argument("--opening-fee-per-lot", type=float, default=15.0)
    parser.add_argument("--commission-per-lot", type=float, default=0.0,
                        help="Additional round-trip commission per lot")
    parser.add_argument("--slippage-per-side", type=float, default=0.02)
    parser.add_argument("--latency-ms", type=int, default=250)
    parser.add_argument("--max-entry-spread", type=float, default=None)
    parser.add_argument("--strategy", choices=("breakout", "pullback_reclaim"),
                        default="breakout")
    parser.add_argument("--lots", type=float, default=0.01)
    parser.add_argument("--max-hold-minutes", type=float, default=45.0)
    parser.add_argument("--trailing-distance-price", type=float, default=0.0)
    parser.add_argument("--trades-output", default="sniper_trades.csv")
    parser.add_argument("--daily-output", default="sniper_daily.csv")
    args = parser.parse_args()

    runner = (run_pullback_reclaim_backtest
              if args.strategy == "pullback_reclaim" else run_sniper_backtest)
    result = runner(
        read_ticks(args.ticks_csv),
        read_bars(args.m5_csv),
        read_bars(args.m15_csv),
        PaperConfig(
            value_per_price_unit_per_lot=args.value_per_price_unit_per_lot,
            round_trip_commission_per_lot=args.commission_per_lot,
            opening_fee_per_lot=args.opening_fee_per_lot,
            adverse_slippage_per_side=args.slippage_per_side,
            entry_latency_ms=args.latency_ms,
            max_entry_spread=args.max_entry_spread,
            trailing_distance_price=args.trailing_distance_price,
        ),
        lots=args.lots,
        max_hold_ms=int(args.max_hold_minutes * 60 * 1000),
    )

    from silent_rapid.replay import write_backtest_results
    write_backtest_results(result, args.trades_output, args.daily_output)
    print(f"Strategy: {args.strategy}")
    print(f"Paper trades: {len(result.trades)}")
    print(f"Skipped signals: {result.skipped_signals}")
    print(f"Risk-limit rejections: {result.risk_rejected_signals}")
    wins = sum(trade.net_pnl > 0 for trade in result.trades)
    net = sum(trade.net_pnl for trade in result.trades)
    gross_profit = sum(trade.net_pnl for trade in result.trades if trade.net_pnl > 0)
    gross_loss = -sum(trade.net_pnl for trade in result.trades if trade.net_pnl < 0)
    profit_factor = gross_profit / gross_loss if gross_loss else float("inf")
    print(f"Net P/L: ${net:.2f}")
    print(f"Win rate: {wins / len(result.trades):.1%}" if result.trades else "Win rate: n/a")
    print(f"Profit factor: {profit_factor:.3f}" if gross_loss else "Profit factor: n/a")
    for day in result.daily:
        print(f"{day.day} | {day.status} | ${day.ending_balance:.2f} | trades={day.trades}")
    print(f"Trade output: {args.trades_output}")
    print(f"Daily output: {args.daily_output}")
    print("Research only: this replay does not send or manage broker orders.")


if __name__ == "__main__":
    main()
