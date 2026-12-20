"""Causal market-regime tagging and trade attribution for research.

Thresholds are computed from observations strictly before the current tick.
This module labels conditions; it does not create or modify trading signals.
"""

from __future__ import annotations

from bisect import bisect_right
from collections import deque
from dataclasses import dataclass
from typing import Iterable, Protocol

from .models import Tick


def _quantile(values: Iterable[float], q: float) -> float | None:
    ordered = sorted(values)
    if not ordered:
        return None
    if not 0.0 <= q <= 1.0:
        raise ValueError("quantile must be between 0 and 1")
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _spread_bucket(value: float, history: deque[float]) -> str:
    median = _quantile(history, 0.50)
    p75 = _quantile(history, 0.75)
    p95 = _quantile(history, 0.95)
    assert median is not None and p75 is not None and p95 is not None
    if value <= median:
        return "LOW"
    if value <= p75:
        return "NORMAL"
    if value <= p95:
        return "ELEVATED"
    return "EXTREME"


def _relative_bucket(value: float, history: deque[float]) -> str:
    low = _quantile(history, 1.0 / 3.0)
    high = _quantile(history, 2.0 / 3.0)
    assert low is not None and high is not None
    if value <= low:
        return "LOW"
    if value <= high:
        return "NORMAL"
    return "HIGH"


def _wat_session(hour: int) -> str:
    # Broad reporting windows, not exchange-open guarantees. DST is not inferred.
    if hour <= 6:
        return "ASIA_EARLY"
    if hour <= 12:
        return "EUROPE_MORNING"
    if hour <= 17:
        return "EUROPE_US_OVERLAP"
    if hour <= 21:
        return "US_LATE"
    return "ROLLOVER"


@dataclass(frozen=True, slots=True)
class RegimeSnapshot:
    time_msc: int
    spread: float
    trailing_range: float
    ticks_in_activity_window: int
    spread_bucket: str
    volatility_bucket: str
    activity_bucket: str
    wat_hour: int
    session_bucket: str
    ready: bool


@dataclass(frozen=True, slots=True)
class RegimePerformance:
    dimension: str
    bucket: str
    trades: int
    net_pnl: float
    average_net_pnl: float
    winning_trades: int
    losing_trades: int


@dataclass(frozen=True, slots=True)
class RegimeReport:
    groups: tuple[RegimePerformance, ...]
    unclassified_trades: int


class TradeLike(Protocol):
    entry_time_msc: int
    net_pnl: float


class RegimeTagger:
    """Tag ticks against rolling, past-only empirical distributions.

    Spread uses prior 50th/75th/95th percentiles. Volatility and tick activity
    use prior 33rd/67th percentiles. Values are relative to the trailing
    sample, not fixed price units; compare results only with symbol/period
    context. The current tick is added only after its label is determined.
    """

    def __init__(
        self,
        *,
        min_observations: int = 100,
        max_observations: int = 5_000,
        max_ticks: int = 100_000,
        volatility_lookback_ms: int = 5_000,
        activity_window_ms: int = 10_000,
        wat_offset_minutes: int = 60,
    ) -> None:
        if min_observations < 2 or max_observations < min_observations:
            raise ValueError("observation limits are inconsistent")
        if max_ticks < 2:
            raise ValueError("max_ticks must be at least 2")
        if volatility_lookback_ms <= 0 or activity_window_ms <= 0:
            raise ValueError("time windows must be positive")
        self.min_observations = min_observations
        self.volatility_lookback_ms = volatility_lookback_ms
        self.activity_window_ms = activity_window_ms
        self.wat_offset_minutes = wat_offset_minutes
        self._ticks: deque[Tick] = deque(maxlen=max_ticks)
        self._spreads: deque[float] = deque(maxlen=max_observations)
        self._ranges: deque[float] = deque(maxlen=max_observations)
        self._activities: deque[float] = deque(maxlen=max_observations)
        self._last_time_msc: int | None = None

    def update(self, tick: Tick) -> RegimeSnapshot:
        tick.validate()
        if self._last_time_msc is not None and tick.time_msc < self._last_time_msc:
            raise ValueError("Ticks must be supplied in chronological order")

        cutoff = tick.time_msc - max(
            self.volatility_lookback_ms, self.activity_window_ms
        )
        while self._ticks and self._ticks[0].time_msc < cutoff:
            self._ticks.popleft()

        activity_cutoff = tick.time_msc - self.activity_window_ms
        activity_count = sum(
            1 for prior in self._ticks if prior.time_msc >= activity_cutoff
        ) + 1

        volatility_cutoff = tick.time_msc - self.volatility_lookback_ms
        reference = next(
            (
                prior for prior in reversed(self._ticks)
                if prior.time_msc <= volatility_cutoff
            ),
            None,
        )
        trailing_range = (
            abs(tick.mid - reference.mid) if reference is not None else 0.0
        )

        ready = len(self._spreads) >= self.min_observations
        if ready:
            spread_bucket = _spread_bucket(tick.spread, self._spreads)
            volatility_bucket = _relative_bucket(trailing_range, self._ranges)
            activity_bucket = _relative_bucket(
                float(activity_count), self._activities
            )
        else:
            spread_bucket = volatility_bucket = activity_bucket = "WARMUP"

        wat_seconds = tick.time_msc // 1000 + self.wat_offset_minutes * 60
        wat_hour = int((wat_seconds % 86_400) // 3_600)
        session = _wat_session(wat_hour)

        snapshot = RegimeSnapshot(
            time_msc=tick.time_msc,
            spread=tick.spread,
            trailing_range=trailing_range,
            ticks_in_activity_window=activity_count,
            spread_bucket=spread_bucket,
            volatility_bucket=volatility_bucket,
            activity_bucket=activity_bucket,
            wat_hour=wat_hour,
            session_bucket=session,
            ready=ready,
        )

        self._ticks.append(tick)
        self._spreads.append(tick.spread)
        self._ranges.append(trailing_range)
        self._activities.append(float(activity_count))
        self._last_time_msc = tick.time_msc
        return snapshot


def summarize_trades_by_regime(
    trades: Iterable[TradeLike],
    snapshots: Iterable[RegimeSnapshot],
) -> RegimeReport:
    """Group results by strategy and by each independent market dimension.

    Each trade is assigned the latest ready regime snapshot at or before its
    entry. Strategy grouping is independent of regime grouping.
    """
    ordered = sorted(snapshots, key=lambda item: item.time_msc)
    times = [item.time_msc for item in ordered]
    dimensions = (
        "spread_bucket",
        "volatility_bucket",
        "activity_bucket",
        "session_bucket",
    )
    grouped: dict[tuple[str, str], list[float]] = {}
    unclassified = 0

    for trade in trades:
        pnl = float(trade.net_pnl)
        strategy = str(getattr(trade, "strategy", "unknown") or "unknown")
        # Strategy totals include every completed trade, even when regime
        # attribution is unavailable during warm-up or outside tick coverage.
        grouped.setdefault(("strategy", strategy), []).append(pnl)
        index = bisect_right(times, trade.entry_time_msc) - 1
        if index < 0 or not ordered[index].ready:
            unclassified += 1
            continue
        regime = ordered[index]
        for dimension in dimensions:
            bucket = getattr(regime, dimension)
            grouped.setdefault((dimension, bucket), []).append(pnl)

    rows = []
    for (dimension, bucket), pnl_values in sorted(grouped.items()):
        total = sum(pnl_values)
        rows.append(RegimePerformance(
            dimension=dimension,
            bucket=bucket,
            trades=len(pnl_values),
            net_pnl=total,
            average_net_pnl=total / len(pnl_values),
            winning_trades=sum(value > 0 for value in pnl_values),
            losing_trades=sum(value < 0 for value in pnl_values),
        ))
    return RegimeReport(tuple(rows), unclassified)
