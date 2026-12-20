"""Executable-price and transaction-cost calculations."""

from __future__ import annotations

from dataclasses import dataclass

from .models import ExecutionEstimate, Side, Signal
from .slippage import SlippageEstimator


@dataclass(frozen=True, slots=True)
class ContractSpec:
    """Broker-confirmed account-currency value per 1.0 price move per 1.0 lot."""

    value_per_price_unit_per_lot: float
    lots: float
    round_trip_commission_account: float

    def validate(self) -> None:
        if self.value_per_price_unit_per_lot <= 0 or self.lots <= 0:
            raise ValueError("Contract value and lots must be positive")
        if self.round_trip_commission_account < 0:
            raise ValueError("Commission cannot be negative")


def estimate_round_trip(
    side: Side,
    bid: float,
    ask: float,
    signal: Signal,
    contract: ContractSpec,
    slippage: SlippageEstimator,
) -> ExecutionEstimate:
    """Estimate a conservative round trip from current quote and prior slippage.

    Spread is charged once for a round trip (entry on one side, exit on the
    opposite side). Slippage is charged on both entry and exit.
    """
    contract.validate()
    signal.validate()
    if ask < bid or bid <= 0:
        raise ValueError("Invalid bid/ask quote")
    value = contract.value_per_price_unit_per_lot * contract.lots
    half_spread = (ask - bid) / 2.0
    slip_side = slippage.estimate_per_side()
    if side is Side.BUY:
        entry = ask
        exit_before_slippage = entry + signal.expected_move_price
    else:
        entry = bid
        exit_before_slippage = entry - signal.expected_move_price
    spread_cost = (ask - bid) * value
    slippage_cost = 2.0 * slip_side * value
    commission = contract.round_trip_commission_account
    total_cost = spread_cost + slippage_cost + commission
    gross = signal.expected_move_price * value
    net = gross - total_cost
    reward_to_cost = gross / total_cost if total_cost > 0 else float("inf")
    # half_spread is retained explicitly in the calculations above as a
    # reminder that entry/exit executable sides differ by one full spread.
    _ = half_spread
    return ExecutionEstimate(
        entry_price=entry,
        exit_price_before_slippage=exit_before_slippage,
        spread_cost_account=spread_cost,
        slippage_cost_account=slippage_cost,
        commission_account=commission,
        total_cost_account=total_cost,
        expected_gross_account=gross,
        expected_net_account=net,
        reward_to_cost=reward_to_cost,
    )
