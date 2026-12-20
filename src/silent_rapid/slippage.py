"""Empirical adverse-slippage tracking in price units."""

from __future__ import annotations

from collections import deque
from statistics import median

from .models import Side


class SlippageEstimator:
    """Tracks realised adverse slippage; estimates use only prior observations."""

    def __init__(self, max_observations: int = 1000, fallback_per_side: float = 0.0) -> None:
        if max_observations < 1 or fallback_per_side < 0:
            raise ValueError("Invalid slippage estimator settings")
        self._observations: deque[float] = deque(maxlen=max_observations)
        self.fallback_per_side = fallback_per_side

    @staticmethod
    def adverse_slippage(side: Side, requested_price: float, fill_price: float) -> float:
        if side is Side.BUY:
            return max(0.0, fill_price - requested_price)
        return max(0.0, requested_price - fill_price)

    def record(self, side: Side, requested_price: float, fill_price: float) -> float:
        adverse = self.adverse_slippage(side, requested_price, fill_price)
        self._observations.append(adverse)
        return adverse

    def estimate_per_side(self) -> float:
        if not self._observations:
            return self.fallback_per_side
        return median(self._observations)

    @property
    def observations(self) -> int:
        return len(self._observations)
