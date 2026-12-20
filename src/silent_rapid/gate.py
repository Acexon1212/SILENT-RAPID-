"""Pre-trade execution-quality gate. This module never sends orders."""

from __future__ import annotations

from dataclasses import dataclass

from .execution import ContractSpec, estimate_round_trip
from .microstructure import MicrostructureEngine
from .models import GateDecision, Signal
from .slippage import SlippageEstimator


@dataclass(frozen=True, slots=True)
class GateConfig:
    max_quote_age_ms: int = 1500
    max_signal_age_ms: int = 1500
    max_spread_price: float = 0.50
    max_spread_to_median: float = 2.0
    min_abs_velocity: float = 0.0
    max_abs_velocity: float = float("inf")
    min_reward_to_cost: float = 3.0
    max_favourable_chase_price: float = float("inf")
    require_velocity_direction: bool = False

    def validate(self) -> None:
        if self.max_quote_age_ms < 0 or self.max_signal_age_ms < 0:
            raise ValueError("Age limits cannot be negative")
        if self.max_spread_price <= 0 or self.max_spread_to_median <= 0:
            raise ValueError("Spread limits must be positive")
        if self.min_reward_to_cost < 0:
            raise ValueError("Reward-to-cost threshold cannot be negative")
        if self.min_abs_velocity < 0 or self.max_abs_velocity <= 0:
            raise ValueError("Invalid velocity limits")
        if self.max_favourable_chase_price <= 0:
            raise ValueError("Maximum favourable chase must be positive")


class ExecutionGate:
    def __init__(
        self,
        market: MicrostructureEngine,
        slippage: SlippageEstimator,
        contract: ContractSpec,
        config: GateConfig | None = None,
    ) -> None:
        self.market = market
        self.slippage = slippage
        self.contract = contract
        self.config = config or GateConfig()
        self.config.validate()

    def evaluate(self, signal: Signal, now_msc: int) -> GateDecision:
        signal.validate()
        snapshot = self.market.snapshot(now_msc)
        reasons: list[str] = []
        cfg = self.config
        tick = snapshot.tick

        if snapshot.age_ms > cfg.max_quote_age_ms:
            reasons.append("STALE_QUOTE")
        if signal.created_time_msc is not None:
            signal_age = now_msc - signal.created_time_msc
            if signal_age < 0:
                reasons.append("SIGNAL_TIMESTAMP_IN_FUTURE")
            elif signal_age > cfg.max_signal_age_ms:
                reasons.append("STALE_SIGNAL")
        if signal.reference_mid_price is not None and signal.max_entry_drift_price is not None:
            favourable_drift = (
                tick.mid - signal.reference_mid_price
                if signal.side.value == "BUY"
                else signal.reference_mid_price - tick.mid
            )
            allowed_chase = min(cfg.max_favourable_chase_price, signal.max_entry_drift_price)
            if favourable_drift > allowed_chase:
                reasons.append("ENTRY_TOO_LATE")

        if tick.spread > cfg.max_spread_price:
            reasons.append("SPREAD_ABOVE_ABSOLUTE_LIMIT")
        if (
            snapshot.spread_median is not None
            and tick.spread > snapshot.spread_median * cfg.max_spread_to_median
        ):
            reasons.append("SPREAD_EXPANSION")

        velocity = snapshot.velocity_price_per_second.get(1, 0.0)
        if abs(velocity) < cfg.min_abs_velocity:
            reasons.append("INSUFFICIENT_TICK_VELOCITY")
        if abs(velocity) > cfg.max_abs_velocity:
            reasons.append("EXCESSIVE_TICK_VELOCITY")
        if cfg.require_velocity_direction:
            aligned = velocity > 0 if signal.side.value == "BUY" else velocity < 0
            if not aligned:
                reasons.append("VELOCITY_NOT_ALIGNED")

        estimate = estimate_round_trip(
            signal.side, tick.bid, tick.ask, signal, self.contract, self.slippage
        )
        if estimate.expected_net_account <= 0:
            reasons.append("EXPECTED_NET_NOT_POSITIVE")
        if estimate.reward_to_cost < cfg.min_reward_to_cost:
            reasons.append("INSUFFICIENT_REWARD_TO_COST")

        return GateDecision(
            allowed=not reasons,
            reasons=tuple(reasons),
            estimate=estimate,
            snapshot=snapshot,
        )
