"""Cost-aware XAUUSD position feasibility checks.

This module is deliberately broker-agnostic. Feed it verified MT5 symbol
properties and explicitly stated cost assumptions; it never places orders.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR


D = Decimal


@dataclass(frozen=True)
class GoldCostModel:
    tick_size: Decimal
    tick_value_per_lot: Decimal
    min_volume: Decimal
    volume_step: Decimal
    commission_per_lot_estimate: Decimal = D("0")
    spread_price: Decimal = D("0")
    slippage_round_turn_price: Decimal = D("0")


@dataclass(frozen=True)
class GoldRiskQuote:
    allowed: bool
    volume: Decimal
    estimated_loss: Decimal
    risk_budget: Decimal
    reason: str


def quote_xauusd_volume(
    *,
    risk_budget: Decimal,
    stop_distance_price: Decimal,
    costs: GoldCostModel,
) -> GoldRiskQuote:
    """Floor volume to broker step and reject if minimum volume breaks budget.

    Tick value is assumed to be the loss value for one tick at one lot, in
    account currency. Commission input must include all known charges reserved for the trade, not an
    assumed fee schedule. Spread and slippage
    are expressed as total price movement per round turn.
    """
    values = (
        risk_budget, stop_distance_price, costs.tick_size,
        costs.tick_value_per_lot, costs.min_volume, costs.volume_step,
        costs.commission_per_lot_estimate, costs.spread_price,
        costs.slippage_round_turn_price,
    )
    if any(value < 0 for value in values):
        raise ValueError("Risk, price distances, and costs cannot be negative")
    if any(value <= 0 for value in (
        risk_budget, stop_distance_price, costs.tick_size,
        costs.tick_value_per_lot, costs.min_volume, costs.volume_step,
    )):
        raise ValueError("Risk budget, stop, tick data, and volume rules must be positive")

    ticks = (stop_distance_price + costs.spread_price +
             costs.slippage_round_turn_price) / costs.tick_size
    loss_per_lot = ticks * costs.tick_value_per_lot + costs.commission_per_lot_estimate
    if loss_per_lot <= 0:
        raise ValueError("Estimated loss per lot must be positive")

    raw_volume = risk_budget / loss_per_lot
    steps = (raw_volume / costs.volume_step).to_integral_value(rounding=ROUND_FLOOR)
    volume = steps * costs.volume_step
    if volume < costs.min_volume:
        min_loss = costs.min_volume * loss_per_lot
        return GoldRiskQuote(
            False, D("0"), min_loss, risk_budget,
            "REJECT: broker minimum volume exceeds the risk budget",
        )

    estimated_loss = volume * loss_per_lot
    if estimated_loss > risk_budget:
        return GoldRiskQuote(
            False, D("0"), estimated_loss, risk_budget,
            "REJECT: estimated loss exceeds the risk budget",
        )
    return GoldRiskQuote(True, volume, estimated_loss, risk_budget, "PASS: cost-aware volume")
