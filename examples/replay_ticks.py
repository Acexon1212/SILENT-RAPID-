"""Replay a tick CSV and print market microstructure diagnostics."""

from __future__ import annotations

import argparse

from silent_rapid.microstructure import MicrostructureEngine
from silent_rapid.replay import read_ticks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", help="CSV with time_msc,bid,ask columns")
    args = parser.parse_args()
    engine = MicrostructureEngine()
    count = 0
    last = None
    for tick in read_ticks(args.csv_path):
        last = engine.update(tick)
        count += 1
    if last is None:
        print("No ticks found.")
        return
    print(f"Ticks replayed: {count}")
    print(f"Last Bid/Ask: {last.tick.bid:.5f} / {last.tick.ask:.5f}")
    print(f"Spread: {last.tick.spread:.5f}")
    print(f"Rolling median spread: {last.spread_median:.5f}")
    print(f"Rolling p95 spread: {last.spread_p95:.5f}")
    for window, velocity in last.velocity_price_per_second.items():
        print(f"Velocity {window}s: {velocity:+.6f} price units/sec")


if __name__ == "__main__":
    main()
