"""Generate an offline EMA pullback signal CSV for SILENT RAPID replay."""
from __future__ import annotations

import argparse
import csv

from silent_rapid.ema_pullback import generate_ema_pullback_instructions
from silent_rapid.replay import read_ticks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv")
    parser.add_argument("--output", default="ema_pullback_signals.csv")
    parser.add_argument("--lots", type=float, default=0.01)
    parser.add_argument("--fast-period", type=int, default=20)
    parser.add_argument("--slow-period", type=int, default=50)
    parser.add_argument("--atr-period", type=int, default=14)
    parser.add_argument("--stop-atr", type=float, default=1.2)
    parser.add_argument("--target-atr", type=float, default=1.5)
    parser.add_argument("--max-hold-ms", type=int, default=600_000)
    args = parser.parse_args()

    instructions = generate_ema_pullback_instructions(
        read_ticks(args.ticks_csv), lots=args.lots,
        fast_period=args.fast_period, slow_period=args.slow_period,
        atr_period=args.atr_period, stop_atr=args.stop_atr,
        target_atr=args.target_atr, max_hold_ms=args.max_hold_ms,
    )
    with open(args.output, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "signal_time_msc", "side", "stop_distance", "target_distance",
            "lots", "max_hold_ms", "strategy",
        ])
        for item in instructions:
            writer.writerow([
                item.signal_time_msc, item.side.value, item.stop_distance,
                item.target_distance, item.lots, item.max_hold_ms, item.strategy,
            ])
    print(f"Offline closed-bar instructions: {len(instructions)}")
    print(f"Saved: {args.output}")
    print("Historical research only; no live signals or orders are sent.")


if __name__ == "__main__":
    main()
