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
    max_spread_price: float = 0.50
    max_spread_to_median: float = 2.0
    min_abs_velocity: float = 0.0
    max_abs_velocity: float = float("inf")
    min_reward_to_cost: float = 3.0
    require_velocity_direction: bool = False

    def validate(self) -> None:
        if self.max_quote_age_ms < 0 or self.max_spread_price <= 0:
            raise ValueError("Invalid quote-age or spread limit")
        if self.max_spread_to_median <= 0 or self.min_reward_to_cost < 0:
            raise ValueError("Invalid spread ratio or reward-to-cost threshold")
        if self.min_abs_velocity < 0 or self.max_abs_velocity <= 0:
            raise ValueError("Invalid velocity limits")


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
