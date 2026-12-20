"""Chronological CSV tick replay utilities."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from pathlib import Path

from .models import Tick


def read_ticks(path: str | Path) -> Iterator[Tick]:
    with Path(path).open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"time_msc", "bid", "ask"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(f"CSV must contain columns: {', '.join(sorted(required))}")
        previous_time = 0
        for row in reader:
            tick = Tick(
                time_msc=int(row["time_msc"]),
                bid=float(row["bid"]),
                ask=float(row["ask"]),
                last=float(row.get("last") or 0),
                volume=float(row.get("volume") or 0),
                flags=int(row.get("flags") or 0),
            )
            tick.validate()
            if tick.time_msc < previous_time:
                raise ValueError("CSV ticks are not in chronological order")
            previous_time = tick.time_msc
            yield tick
