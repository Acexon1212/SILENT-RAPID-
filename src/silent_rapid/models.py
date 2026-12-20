"""Typed data structures shared by the SILENT RAPID research engine."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass(frozen=True, slots=True)
class Tick:
    time_msc: int
    bid: float
    ask: float
    last: float = 0.0
    volume: float = 0.0
    flags: int = 0

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2.0

    @property
    def spread(self) -> float:
        return self.ask - self.bid

    def validate(self) -> None:
        if self.time_msc <= 0:
            raise ValueError("time_msc must be a positive Unix timestamp in milliseconds")
        if self.bid <= 0 or self.ask <= 0:
            raise ValueError("Bid and Ask must be positive")
        if self.ask < self.bid:
            raise ValueError("Crossed quote: Ask is below Bid")


@dataclass(frozen=True, slots=True)
class Signal:
    side: Side
    expected_move_price: float
    strategy: str = "unspecified"
    signal_id: str = ""
    created_time_msc: int | None = None
    reference_mid_price: float | None = None
    max_entry_drift_price: float | None = None

    def validate(self) -> None:
        if self.expected_move_price <= 0:
            raise ValueError("expected_move_price must be positive")
        if self.created_time_msc is not None and self.created_time_msc <= 0:
            raise ValueError("created_time_msc must be positive")
        if self.reference_mid_price is not None and self.reference_mid_price <= 0:
            raise ValueError("reference_mid_price must be positive")
        if self.max_entry_drift_price is not None and self.max_entry_drift_price <= 0:
            raise ValueError("max_entry_drift_price must be positive")


@dataclass(frozen=True, slots=True)
class MarketSnapshot:
    tick: Tick
    age_ms: int
    spread_median: float | None
    spread_p95: float | None
    velocity_price_per_second: dict[int, float]


@dataclass(frozen=True, slots=True)
class ExecutionEstimate:
    entry_price: float
    exit_price_before_slippage: float
    spread_cost_account: float
    slippage_cost_account: float
    commission_account: float
    total_cost_account: float
    expected_gross_account: float
    expected_net_account: float
    reward_to_cost: float


@dataclass(frozen=True, slots=True)
class GateDecision:
    allowed: bool
    reasons: tuple[str, ...]
    estimate: ExecutionEstimate | None
    snapshot: MarketSnapshot
