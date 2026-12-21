"""Frozen V13.4 M15 rejection filters and candidate-selection semantics.

This module encodes notebook cell 48A/48B selection rules only. It does not
rebuild V8 indicators, setup12 affordability, or execute81 fills.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable


@dataclass(frozen=True, slots=True)
class V13Features:
    hour_utc: int
    m15_open: float
    m15_high: float
    m15_low: float
    m15_close: float
    m15_atr14: float
    m5_close: float
    m5_ema9: float
    m5_ema20: float
    m15_ema9: float
    m15_ema20: float

    @property
    def upper_wick_pct(self) -> float:
        candle_range = self.m15_high - self.m15_low
        if candle_range <= 0:
            return math.nan
        return 100.0 * (
            self.m15_high - max(self.m15_open, self.m15_close)
        ) / candle_range

    @property
    def range_atr(self) -> float:
        if not math.isfinite(self.m15_atr14) or self.m15_atr14 <= 0:
            return math.nan
        return (self.m15_high - self.m15_low) / self.m15_atr14

    @property
    def in_session(self) -> bool:
        return 12 <= self.hour_utc < 17

    def qualifies(self, filter_name: str) -> bool:
        wick = self.upper_wick_pct
        range_atr = self.range_atr
        session = self.in_session
        wick60 = math.isfinite(wick) and wick >= 60.0
        wick65 = math.isfinite(wick) and wick >= 65.0
        range_ok = math.isfinite(range_atr) and range_atr >= 1.0
        rsi_unavailable = False  # RSI filters are not frozen V13.4 candidates.
        del rsi_unavailable

        filters = {
            "CONTROL": True,
            "SESSION": session,
            "WICK60": wick60,
            "WICK65": wick65,
            "RANGE": range_ok,
            "EMA": (
                self.m5_ema9 >= self.m5_ema20
                and self.m15_ema9 >= self.m15_ema20
            ),
            "BELOW_EMA": self.m5_close < self.m5_ema20,
            "SESSION_WICK": session and wick60,
            "SESSION_RANGE": session and range_ok,
            "SESSION_EMA": (
                session
                and self.m5_ema9 >= self.m5_ema20
                and self.m15_ema9 >= self.m15_ema20
            ),
        }
        try:
            return filters[filter_name]
        except KeyError as exc:
            raise ValueError(f"Unknown V13.4 filter: {filter_name}") from exc


@dataclass(frozen=True, slots=True)
class FrozenCandidate:
    candidate_id: str
    filter_name: str
    method: str
    rank: int = 3


CANDIDATES: dict[str, FrozenCandidate] = {
    "A": FrozenCandidate("A", "SESSION_EMA", "ORIGINAL_THIRD"),
    "B": FrozenCandidate("B", "SESSION", "ORIGINAL_THIRD"),
    "C": FrozenCandidate("C", "WICK60", "FILTERED_THIRD"),
    "D": FrozenCandidate("D", "SESSION_RANGE", "ORIGINAL_THIRD"),
    "E": FrozenCandidate("E", "BELOW_EMA", "ORIGINAL_THIRD"),
    "CONTROL": FrozenCandidate("CONTROL", "CONTROL", "ORIGINAL_THIRD"),
}


@dataclass(frozen=True, slots=True)
class SignalCandidate:
    """One chronological M15_REJECTION SELL signal.

    setup_valid and affordable represent the results of the original
    setup12/account checks; this module intentionally does not approximate them.
    """
    timestamp: object
    features: V13Features
    setup_valid: bool
    affordable: bool


@dataclass(frozen=True, slots=True)
class Selection:
    selected: SignalCandidate | None
    examined_executable: int
    reason: str


def select_entry(
    candidate: FrozenCandidate,
    signals: Iterable[SignalCandidate],
) -> Selection:
    """Apply ORIGINAL_THIRD or FILTERED_THIRD exactly as notebook cell 48B."""
    count = 0
    for signal in signals:
        if not signal.setup_valid or not signal.affordable:
            continue

        qualifies = signal.features.qualifies(candidate.filter_name)

        if candidate.method == "ORIGINAL_THIRD":
            count += 1
            if count < candidate.rank:
                continue
            if not qualifies:
                return Selection(None, count, "THIRD_EXECUTABLE_SIGNAL_FAILED_FILTER")
            return Selection(signal, count, "SELECTED_ORIGINAL_THIRD")

        if candidate.method == "FILTERED_THIRD":
            if not qualifies:
                continue
            count += 1
            if count < candidate.rank:
                continue
            return Selection(signal, count, "SELECTED_THIRD_FILTERED_SIGNAL")

        raise ValueError(f"Unknown selection method: {candidate.method}")

    return Selection(None, count, "NO_QUALIFYING_RANKED_SIGNAL")
