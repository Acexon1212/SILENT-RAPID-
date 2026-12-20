"""Rolling quote and tick-velocity measurements."""

from __future__ import annotations

from collections import deque
from statistics import median
from typing import Iterable

from .models import MarketSnapshot, Tick


def percentile(values: Iterable[float], quantile: float) -> float | None:
    """Nearest-rank percentile, avoiding a third-party numerical dependency."""
    ordered = sorted(values)
    if not ordered:
        return None
    if not 0 <= quantile <= 1:
        raise ValueError("quantile must be between 0 and 1")
    index = max(0, min(len(ordered) - 1, int((len(ordered) - 1) * quantile + 0.999999)))
    return ordered[index]


class MicrostructureEngine:
    """Maintains a bounded tick history and derives quote-quality features."""

    def __init__(
        self,
        spread_window: int = 500,
        velocity_windows_seconds: tuple[int, ...] = (1, 3, 8),
        max_history: int = 10_000,
    ) -> None:
        if spread_window < 1 or max_history < 2:
            raise ValueError("history sizes must be positive")
        if not velocity_windows_seconds or any(w <= 0 for w in velocity_windows_seconds):
            raise ValueError("velocity windows must be positive")
        self._ticks: deque[Tick] = deque(maxlen=max_history)
        self._spreads: deque[float] = deque(maxlen=spread_window)
        self.velocity_windows = velocity_windows_seconds

    def update(self, tick: Tick) -> MarketSnapshot:
        tick.validate()
        if self._ticks and tick.time_msc < self._ticks[-1].time_msc:
            raise ValueError("Ticks must be supplied in chronological order")
        self._ticks.append(tick)
        self._spreads.append(tick.spread)
        velocities = {
            window: self._velocity(tick, window * 1000)
            for window in self.velocity_windows
        }
        return MarketSnapshot(
            tick=tick,
            age_ms=0,
            spread_median=median(self._spreads),
            spread_p95=percentile(self._spreads, 0.95),
            velocity_price_per_second=velocities,
        )

    def snapshot(self, now_msc: int | None = None) -> MarketSnapshot:
        if not self._ticks:
            raise ValueError("No ticks have been received")
        tick = self._ticks[-1]
        age = 0 if now_msc is None else max(0, now_msc - tick.time_msc)
        velocities = {
            window: self._velocity(tick, window * 1000)
            for window in self.velocity_windows
        }
        return MarketSnapshot(
            tick=tick,
            age_ms=age,
            spread_median=median(self._spreads) if self._spreads else None,
            spread_p95=percentile(self._spreads, 0.95),
            velocity_price_per_second=velocities,
        )

    def _velocity(self, latest: Tick, lookback_ms: int) -> float:
        target_time = latest.time_msc - lookback_ms
        reference = None
        for candidate in reversed(self._ticks):
            if candidate.time_msc <= target_time:
                reference = candidate
                break
        if reference is None:
            return 0.0
        elapsed_seconds = (latest.time_msc - reference.time_msc) / 1000.0
        if elapsed_seconds <= 0:
            return 0.0
        return (latest.mid - reference.mid) / elapsed_seconds
