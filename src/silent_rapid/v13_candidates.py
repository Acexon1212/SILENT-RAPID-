"""Source-faithful V13.4 candidate filters and rank selection.

This module deliberately contains no price aggregation or trade execution.
Those require the original V8/V13.1 data and execution parity gates.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Mapping, Sequence


@dataclass(frozen=True, slots=True)
class V134Candidate:
    candidate_id: str
    filter_name: str
    method: str = "ORIGINAL_THIRD"
    rank: int = 3
    side: int = -1


FROZEN_V134: Mapping[str, V134Candidate] = {
    "A": V134Candidate("A", "SESSION_EMA"),
    "B": V134Candidate("B", "SESSION"),
    "C": V134Candidate("C", "WICK60", "FILTERED_THIRD"),
    "D": V134Candidate("D", "SESSION_RANGE"),
    "E": V134Candidate("E", "BELOW_EMA"),
    "CONTROL": V134Candidate("CONTROL", "CONTROL"),
}


@dataclass(frozen=True, slots=True)
class V134Selection:
    selected_index: int | None
    valid_affordable_rank: int
    qualifying_rank: int
    reason: str


def v134_filter_flags(row: Mapping[str, float], utc_hour: int) -> dict[str, bool]:
    """Calculate V13.3 flags from completed V8 M5/M15 values."""
    o = float(row["M15_Open"])
    h = float(row["M15_High"])
    low = float(row["M15_Low"])
    close = float(row["M15_Close"])
    atr15 = float(row["M15_ATR14"])
    m5_ema9 = float(row["M5_EMA9"])
    m5_ema20 = float(row["M5_EMA20"])
    m15_ema9 = float(row["M15_EMA9"])
    m15_ema20 = float(row["M15_EMA20"])
    m5_close = float(row["M5_Close"])

    candle_range = h - low
    wick_pct = (
        100.0 * (h - max(o, close)) / candle_range
        if candle_range > 0 else float("nan")
    )
    range_atr = (
        candle_range / atr15
        if isfinite(atr15) and atr15 > 0 else float("nan")
    )
    session_ok = 12 <= int(utc_hour) < 17
    wick60 = isfinite(wick_pct) and wick_pct >= 60.0
    range_ok = isfinite(range_atr) and range_atr >= 1.0
    ema_ok = m5_ema9 >= m5_ema20 and m15_ema9 >= m15_ema20
    below_ema = m5_close < m5_ema20

    return {
        "CONTROL": True,
        "SESSION": session_ok,
        "WICK60": wick60,
        "SESSION_EMA": session_ok and ema_ok,
        "SESSION_RANGE": session_ok and range_ok,
        "BELOW_EMA": below_ema,
    }


def select_v134_entry(
    candidate: V134Candidate,
    opportunities: Sequence[tuple[int, bool, bool] | tuple[int, bool, bool, bool]],
) -> V134Selection:
    """Select rank exactly as run133 did.

    Each opportunity is (source_index, setup_valid, affordable, qualifies).
    Invalid or unaffordable setups do not increment either rank. ORIGINAL_THIRD counts
    valid+affordable setups, then terminates on a non-qualifying third setup.
    FILTERED_THIRD counts only valid+affordable setups whose filter qualifies.
    """
    if candidate.method not in {"ORIGINAL_THIRD", "FILTERED_THIRD"}:
        raise ValueError(f"unsupported V13.4 selection method: {candidate.method}")
    if candidate.rank < 1:
        raise ValueError("rank must be >= 1")

    valid_rank = 0
    qualifying_rank = 0
    for opportunity in opportunities:
        if len(opportunity) == 3:
            index, setup_valid, qualifies = opportunity
            affordable = True
        elif len(opportunity) == 4:
            index, setup_valid, affordable, qualifies = opportunity
        else:
            raise ValueError("opportunities must contain 3 or 4 fields")
        if not setup_valid or not affordable:
            continue
        qualifies = bool(qualifies)
        valid_rank += 1
        if candidate.method == "ORIGINAL_THIRD":
            if valid_rank < candidate.rank:
                continue
            if not qualifies:
                return V134Selection(None, valid_rank, qualifying_rank, "RANK_FILTER_REJECTED")
            return V134Selection(index, valid_rank, qualifying_rank + 1, "SELECTED")
        if qualifies:
            qualifying_rank += 1
            if qualifying_rank == candidate.rank:
                return V134Selection(index, valid_rank, qualifying_rank, "SELECTED")

    return V134Selection(None, valid_rank, qualifying_rank, "RANK_NOT_REACHED")
