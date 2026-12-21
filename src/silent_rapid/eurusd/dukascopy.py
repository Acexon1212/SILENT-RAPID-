"""Dukascopy EUR/USD hourly tick adapter (independent-market proxy data).

Dukascopy .bi5 files contain 20-byte records:
milliseconds-from-hour, ask integer, bid integer, ask volume float, bid
volume float. EURUSD price scale is 1e-5. Verify format and provenance against
source metadata before promoting any archive to a research dataset.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import lzma
import struct
from typing import Iterable

RECORD = struct.Struct(">IIIff")
PRICE_SCALE = 100_000


@dataclass(frozen=True)
class Tick:
    timestamp: datetime
    bid: float
    ask: float
    ask_volume: float
    bid_volume: float


def decode_bi5(payload: bytes, hour_start: datetime) -> list[Tick]:
    if hour_start.tzinfo is None:
        raise ValueError("hour_start must be timezone-aware")
    if hour_start.minute or hour_start.second or hour_start.microsecond:
        raise ValueError("hour_start must be aligned to an hour")
    try:
        raw = lzma.decompress(payload) if payload else b""
    except lzma.LZMAError as exc:
        raise ValueError("corrupt BI5 payload: invalid LZMA stream") from exc
    if len(raw) % RECORD.size:
        raise ValueError("corrupt BI5 payload: byte count is not record-aligned")
    base = hour_start.astimezone(timezone.utc)
    ticks = []
    previous_ms = -1
    for offset in range(0, len(raw), RECORD.size):
        ms, ask_i, bid_i, ask_vol, bid_vol = RECORD.unpack_from(raw, offset)
        if ms < previous_ms or ms >= 3_600_000:
            raise ValueError("invalid or out-of-order tick offset")
        ask, bid = ask_i / PRICE_SCALE, bid_i / PRICE_SCALE
        if bid <= 0 or ask < bid:
            raise ValueError("invalid or crossed Bid/Ask quote")
        ticks.append(Tick(base + timedelta(milliseconds=ms), bid, ask, ask_vol, bid_vol))
        previous_ms = ms
    return ticks


def validate_ticks(ticks: Iterable[Tick]) -> dict:
    count = 0
    previous = None
    gaps = 0
    for tick in ticks:
        if tick.timestamp.tzinfo is None:
            raise ValueError("tick timestamps must be timezone-aware")
        if tick.bid <= 0 or tick.ask < tick.bid:
            raise ValueError("invalid quote")
        if previous is not None:
            if tick.timestamp < previous:
                raise ValueError("timestamps are not chronological")
            if (tick.timestamp - previous).total_seconds() > 60:
                gaps += 1
        previous = tick.timestamp
        count += 1
    return {"tick_count": count, "gaps_over_60_seconds": gaps,
            "status": "EMPTY" if count == 0 else "VALIDATED_BASIC"}
