"""Convert Dukascopy-node tick CSV to SILENT RAPID's canonical tick schema."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def convert(source: Path, destination: Path) -> tuple[int, int]:
    required = {"timestamp", "askPrice", "bidPrice"}
    count = 0
    previous_time = 0
    with source.open("r", newline="", encoding="utf-8-sig") as input_handle:
        reader = csv.DictReader(input_handle)
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(
                "Dukascopy CSV must contain timestamp,askPrice,bidPrice columns"
            )
        with destination.open("w", newline="", encoding="utf-8") as output_handle:
            writer = csv.writer(output_handle)
            writer.writerow(["time_msc", "bid", "ask", "last", "volume", "flags"])
            for line_number, row in enumerate(reader, start=2):
                timestamp = int(row["timestamp"])
                bid = float(row["bidPrice"])
                ask = float(row["askPrice"])
                if timestamp <= 0 or bid <= 0 or ask <= 0 or ask < bid:
                    raise ValueError(f"Invalid tick quote at source line {line_number}")
                if timestamp < previous_time:
                    raise ValueError(
                        f"Out-of-order timestamp at source line {line_number}; "
                        "input was not sorted or repaired."
                    )
                # Dukascopy tick volumes are quoted available size, not MT5
                # traded volume. Leave canonical trade-volume field at zero.
                writer.writerow([timestamp, bid, ask, 0, 0, 0])
                previous_time = timestamp
                count += 1
    return count, previous_time


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_csv")
    parser.add_argument("--output", default="dukascopy_ticks.csv")
    args = parser.parse_args()

    source = Path(args.source_csv)
    destination = Path(args.output)
    count, last_timestamp = convert(source, destination)
    if count == 0:
        raise SystemExit("No ticks found; refusing to create an empty research dataset.")
    print(f"Converted {count:,} ticks -> {destination}")
    print(f"Last timestamp (UTC ms): {last_timestamp}")
    print("Source: Dukascopy; not the intended broker's execution feed.")


if __name__ == "__main__":
    main()
