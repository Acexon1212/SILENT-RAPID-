"""Attribute completed paper trades to causal regimes and strategies.

Inputs:
  ticks.csv: time_msc,bid,ask (optional last,volume,flags)
  trades.csv: completed replay export containing entry_time_msc,net_pnl,strategy

The trade file must contain actual replay outputs, not hand-created or
future-derived labels. This is a diagnostic report, not a strategy optimizer.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from silent_rapid.regime import RegimeTagger, summarize_trades_by_regime
from silent_rapid.replay import read_ticks


def read_trade_outcomes(path: str):
    with Path(path).open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"entry_time_msc", "net_pnl"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(
                "Trade CSV must contain columns: entry_time_msc,net_pnl"
            )
        for row in reader:
            yield _TradeOutcome(
                entry_time_msc=int(row["entry_time_msc"]),
                net_pnl=float(row["net_pnl"]),
                strategy=row.get("strategy") or "unknown",
            )


class _TradeOutcome:
    def __init__(self, entry_time_msc: int, net_pnl: float, strategy: str) -> None:
        self.entry_time_msc = entry_time_msc
        self.net_pnl = net_pnl
        self.strategy = strategy


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv", help="Chronological broker tick CSV")
    parser.add_argument("trades_csv", help="Completed paper-trade outcomes CSV")
    parser.add_argument("--output", default="regime_report.csv")
    parser.add_argument("--min-observations", type=int, default=100)
    parser.add_argument("--max-observations", type=int, default=5_000)
    parser.add_argument("--volatility-lookback-ms", type=int, default=5_000)
    parser.add_argument("--activity-window-ms", type=int, default=10_000)
    parser.add_argument("--wat-offset-minutes", type=int, default=60)
    args = parser.parse_args()

    tagger = RegimeTagger(
        min_observations=args.min_observations,
        max_observations=args.max_observations,
        volatility_lookback_ms=args.volatility_lookback_ms,
        activity_window_ms=args.activity_window_ms,
        wat_offset_minutes=args.wat_offset_minutes,
    )
    snapshots = [tagger.update(tick) for tick in read_ticks(args.ticks_csv)]
    report = summarize_trades_by_regime(
        read_trade_outcomes(args.trades_csv), snapshots
    )

    output = Path(args.output)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "dimension", "bucket", "trades", "net_pnl",
            "average_net_pnl", "winning_trades", "losing_trades",
        ])
        for group in report.groups:
            writer.writerow([
                group.dimension,
                group.bucket,
                group.trades,
                f"{group.net_pnl:.8f}",
                f"{group.average_net_pnl:.8f}",
                group.winning_trades,
                group.losing_trades,
            ])

    print(f"Ticks classified: {sum(item.ready for item in snapshots)} / {len(snapshots)}")
    print(f"Trades not attributable (warm-up or no prior quote): {report.unclassified_trades}")
    print(f"Report written: {output}")
    for group in report.groups:
        print(
            f"{group.dimension}={group.bucket}: n={group.trades}, "
            f"net={group.net_pnl:.4f}, mean={group.average_net_pnl:.4f}, "
            f"wins={group.winning_trades}, losses={group.losing_trades}"
        )


if __name__ == "__main__":
    main()
