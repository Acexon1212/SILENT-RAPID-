"""Build completed Bid-price M5/M15 OHLC candles from normalized tick CSV."""
from __future__ import annotations

import argparse
import csv


def write_bars(tick_csv: str, output_csv: str, interval_ms: int, price_field: str, end_time_msc: int | None) -> int:
    count = 0
    current_bucket: int | None = None
    opening = high = low = close = 0.0
    previous_time = 0

    with open(tick_csv, newline="", encoding="utf-8") as source, open(
        output_csv, "w", newline="", encoding="utf-8"
    ) as target:
        reader = csv.DictReader(source)
        if not {"time_msc", price_field}.issubset(reader.fieldnames or ()):
            raise ValueError(f"Input must contain time_msc and {price_field}")
        writer = csv.writer(target)
        writer.writerow(["time_msc", "open", "high", "low", "close"])

        def flush(bucket: int) -> None:
            nonlocal count
            writer.writerow([bucket + interval_ms, opening, high, low, close])
            count += 1

        for row in reader:
            time_msc = int(row["time_msc"])
            price = float(row[price_field])
            if time_msc <= 0 or price <= 0:
                raise ValueError("Tick timestamps and prices must be positive")
            if time_msc >= end_time_msc:
                raise ValueError("Tick lies outside the declared exclusive data range")
            if time_msc < previous_time:
                raise ValueError("Tick CSV must be chronological")
            previous_time = time_msc
            bucket = (time_msc // interval_ms) * interval_ms

            if current_bucket is None:
                current_bucket = bucket
                opening = high = low = close = price
            elif bucket == current_bucket:
                high = max(high, price)
                low = min(low, price)
                close = price
            elif bucket > current_bucket:
                flush(current_bucket)
                current_bucket = bucket
                opening = high = low = close = price
            else:
                raise ValueError("Tick bucket order moved backwards")

        if current_bucket is not None and end_time_msc is not None and current_bucket + interval_ms <= end_time_msc:
            flush(current_bucket)

    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv")
    parser.add_argument("--m5-output", default="m5_closed.csv")
    parser.add_argument("--m15-output", default="m15_closed.csv")
    parser.add_argument("--price-field", choices=("bid", "ask"), default="bid")
    parser.add_argument("--end-time-ms", type=int, required=True,
                        help="Exclusive end of the downloaded UTC range; prevents using a partial final candle")
    args = parser.parse_args()

    if args.end_time_ms <= 0:
        raise ValueError("--end-time-ms must be a positive Unix millisecond timestamp")
    m5_count = write_bars(args.ticks_csv, args.m5_output, 5 * 60 * 1000, args.price_field, args.end_time_ms)
    m15_count = write_bars(args.ticks_csv, args.m15_output, 15 * 60 * 1000, args.price_field, args.end_time_ms)
    print(f"M5 completed bars: {m5_count} -> {args.m5_output}")
    print(f"M15 completed bars: {m15_count} -> {args.m15_output}")
    print(f"Chart price field: {args.price_field}")


if __name__ == "__main__":
    main()
