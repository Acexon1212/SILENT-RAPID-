"""Chronological CSV tick and signal replay utilities."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from pathlib import Path

from .backtest import TradeInstruction
from .models import Side, Tick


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


def read_instructions(path: str | Path) -> Iterator[TradeInstruction]:
    """Read precomputed signals; this file does not generate a strategy."""
    with Path(path).open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {
            "signal_time_msc", "side", "stop_distance", "target_distance", "lots"
        }
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(f"Signal CSV must contain columns: {', '.join(sorted(required))}")
        previous_time = 0
        for row in reader:
            instruction = TradeInstruction(
                signal_time_msc=int(row["signal_time_msc"]),
                side=Side(row["side"].strip().upper()),
                stop_distance=float(row["stop_distance"]),
                target_distance=float(row["target_distance"]),
                lots=float(row["lots"]),
                max_hold_ms=int(row.get("max_hold_ms") or 30_000),
                strategy=row.get("strategy") or "external_signal",
            )
            instruction.validate()
            if instruction.signal_time_msc < previous_time:
                raise ValueError("Signal rows are not chronological")
            previous_time = instruction.signal_time_msc
            yield instruction
