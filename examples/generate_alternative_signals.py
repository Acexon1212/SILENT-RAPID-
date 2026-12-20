"""Generate two alternative offline M1 strategy instruction CSVs."""
from __future__ import annotations

import argparse
import csv

from silent_rapid.alternative_strategies import (
    generate_support_resistance_instructions,
    generate_volatility_breakout_instructions,
)
from silent_rapid.replay import read_ticks


def write_instructions(path, instructions):
    with open(path, "w", newline="", encoding="utf-8") as handle:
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv")
    parser.add_argument("--sr-output", default="support_resistance_signals.csv")
    parser.add_argument("--breakout-output", default="volatility_breakout_signals.csv")
    parser.add_argument("--lots", type=float, default=0.01)
    args = parser.parse_args()
    ticks = list(read_ticks(args.ticks_csv))
    sr = generate_support_resistance_instructions(ticks, lots=args.lots)
    breakout = generate_volatility_breakout_instructions(ticks, lots=args.lots)
    write_instructions(args.sr_output, sr)
    write_instructions(args.breakout_output, breakout)
    print(f"Support/resistance rejection instructions: {len(sr)}")
    print(f"Volatility breakout instructions: {len(breakout)}")
    print("Offline historical research only; no live signals or orders sent.")


if __name__ == "__main__":
    main()
