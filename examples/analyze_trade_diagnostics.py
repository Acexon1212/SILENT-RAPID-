"""Explain completed replay trades with MFE/MAE, costs and strategy statistics.

This is strictly post-trade analysis. Excursion metrics are not valid inputs
for the trade's own entry decision.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from silent_rapid.diagnostics import diagnose_trades, summarize_diagnostics
from silent_rapid.models import Side
from silent_rapid.replay import read_ticks
from silent_rapid.backtest import PaperTradeResult


def read_trades(path: str):
    with Path(path).open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"signal_time_msc", "entry_time_msc", "exit_time_msc", "side",
                    "entry_fill", "exit_fill", "lots", "gross_pnl", "commission",
                    "net_pnl", "exit_reason", "strategy", "challenge_day", "balance_after"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("Input must be a completed_trades.csv replay export")
        for row in reader:
            yield PaperTradeResult(
                signal_time_msc=int(row["signal_time_msc"]),
                entry_time_msc=int(row["entry_time_msc"]),
                exit_time_msc=int(row["exit_time_msc"]),
                side=Side(row["side"].upper()),
                entry_fill=float(row["entry_fill"]),
                exit_fill=float(row["exit_fill"]),
                lots=float(row["lots"]),
                gross_pnl=float(row["gross_pnl"]),
                commission=float(row["commission"]),
                net_pnl=float(row["net_pnl"]),
                exit_reason=row["exit_reason"],
                strategy=row["strategy"],
                challenge_day=row["challenge_day"],
                balance_after=float(row["balance_after"]),
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv")
    parser.add_argument("completed_trades_csv")
    parser.add_argument("--value-per-price-unit-per-lot", type=float, required=True)
    parser.add_argument("--output", default="trade_diagnostics.csv")
    args = parser.parse_args()
    diagnostics = diagnose_trades(
        read_ticks(args.ticks_csv), read_trades(args.completed_trades_csv),
        value_per_price_unit_per_lot=args.value_per_price_unit_per_lot,
    )
    output = Path(args.output)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "strategy", "side", "entry_time_msc", "exit_time_msc", "hold_ms",
            "exit_reason", "net_pnl", "gross_pnl", "commission",
            "entry_spread", "exit_spread", "mfe_price", "mae_price",
            "mfe_account", "mae_account",
        ])
        for item in diagnostics:
            writer.writerow([
                item.strategy, item.side, item.entry_time_msc, item.exit_time_msc,
                item.hold_ms, item.exit_reason, item.net_pnl, item.gross_pnl,
                item.commission, item.entry_spread, item.exit_spread,
                item.max_favourable_excursion_price, item.max_adverse_excursion_price,
                item.max_favourable_excursion_account, item.max_adverse_excursion_account,
            ])
    print(f"Trade diagnostics written: {output}")
    for item in summarize_diagnostics(diagnostics):
        pf = "inf" if item.profit_factor == float("inf") else (
            "n/a" if item.profit_factor is None else f"{item.profit_factor:.3f}"
        )
        print(
            f"{item.strategy}: n={item.trades}, win_rate={item.win_rate:.1%}, "
            f"net={item.net_pnl:.4f}, expectancy={item.expectancy:.4f}, "
            f"profit_factor={pf}, max_drawdown={item.max_drawdown:.4f}, "
            f"avg_hold_ms={item.average_hold_ms:.0f}"
        )


if __name__ == "__main__":
    main()
