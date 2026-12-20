"""Run a research-only XAUUSD tick replay using a supplied signal CSV."""

from __future__ import annotations

import argparse

from silent_rapid.backtest import PaperConfig, run_backtest
from silent_rapid.replay import read_instructions, read_ticks, write_backtest_results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv")
    parser.add_argument("signals_csv")
    parser.add_argument("--value-per-price-unit-per-lot", type=float, required=True)
    parser.add_argument("--commission-per-lot", type=float, default=0.0,
                        help="Total round-trip commission in account currency per lot")
    parser.add_argument("--opening-fee-per-lot", type=float, default=0.0,
                        help="Broker fee charged once on entry, in account currency per lot")
    parser.add_argument("--slippage-per-side", type=float, default=0.0,
                        help="Adverse slippage in price units per fill; calibrate from broker fills")
    parser.add_argument("--latency-ms", type=int, default=0)
    parser.add_argument("--max-entry-wait-ms", type=int, default=2000)
    parser.add_argument("--max-entry-spread", type=float, default=None,
                        help="Skip an entry when the actual fill-time spread exceeds this price value")
    parser.add_argument("--wat-offset-minutes", type=int, default=60)
    parser.add_argument("--session-start-wat", type=int, default=13)
    parser.add_argument("--session-end-wat", type=int, default=17)
    parser.add_argument("--max-trades-per-day", type=int, default=3)
    parser.add_argument("--break-even-trigger", type=float, default=1.25)
    parser.add_argument("--trailing-distance-price", type=float, default=0.0)
    parser.add_argument("--trades-output", default="completed_trades.csv")
    parser.add_argument("--daily-output", default="daily_challenge.csv")
    args = parser.parse_args()

    result = run_backtest(
        read_ticks(args.ticks_csv),
        read_instructions(args.signals_csv),
        PaperConfig(
            value_per_price_unit_per_lot=args.value_per_price_unit_per_lot,
            round_trip_commission_per_lot=args.commission_per_lot,
            opening_fee_per_lot=args.opening_fee_per_lot,
            adverse_slippage_per_side=args.slippage_per_side,
            entry_latency_ms=args.latency_ms,
            max_entry_wait_ms=args.max_entry_wait_ms,
            max_entry_spread=args.max_entry_spread,
            day_utc_offset_minutes=args.wat_offset_minutes,
            session_start_hour_wat=args.session_start_wat,
            session_end_hour_wat=args.session_end_wat,
            max_trades_per_day=args.max_trades_per_day,
            break_even_trigger_account=args.break_even_trigger,
            trailing_distance_price=args.trailing_distance_price,
            equity_profit_lock=True,
        ),
    )
    write_backtest_results(result, args.trades_output, args.daily_output)

    print(f"Completed paper trades: {len(result.trades)}")
    print(f"Skipped signals: {result.skipped_signals}")
    for day in result.daily:
        print(
            f"{day.day} | {day.status:10s} | balance=${day.ending_balance:.2f} "
            f"| closed trades={day.trades}"
        )
    print(f"Trade fills exported: {args.trades_output}")
    print(f"Daily outcomes exported: {args.daily_output}")
    if result.trades:
        wins = sum(trade.net_pnl > 0 for trade in result.trades)
        net = sum(trade.net_pnl for trade in result.trades)
        print(f"Trade win rate: {wins / len(result.trades):.1%}")
        print(f"Total net P/L across replay: ${net:.2f}")
        print("These results are only as valid as the supplied ticks, signals and cost inputs.")


if __name__ == "__main__":
    main()
