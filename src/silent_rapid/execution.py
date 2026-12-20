"""Executable-price and transaction-cost calculations."""

from __future__ import annotations

from dataclasses import dataclass

from .models import ExecutionEstimate, Side, Signal
from .slippage import SlippageEstimator


@dataclass(frozen=True, slots=True)
class ContractSpec:
    """Broker-confirmed contract value and per-trade fees in account currency."""

    value_per_price_unit_per_lot: float
    lots: float
    round_trip_commission_account: float
    opening_fee_account: float = 0.0

    def validate(self) -> None:
        if self.value_per_price_unit_per_lot <= 0 or self.lots <= 0:
            raise ValueError("Contract value and lots must be positive")
        if self.round_trip_commission_account < 0 or self.opening_fee_account < 0:
            raise ValueError("Fees cannot be negative")


def estimate_round_trip(
    side: Side,
    bid: float,
    ask: float,
    signal: Signal,
    contract: ContractSpec,
    slippage: SlippageEstimator,
) -> ExecutionEstimate:
    """Estimate a round trip using expected favourable MID-price movement.

    Entry is executable at Ask for BUY and Bid for SELL. Exit is estimated
    from the opposite executable side. Current spread is used as a proxy for
    exit spread; later versions should model a spread distribution at exit.
    Slippage is charged on both entry and exit. A broker opening fee is
    included once, separately from any round-trip commission.
    """
    contract.validate()
    signal.validate()
    if ask < bid or bid <= 0:
        raise ValueError("Invalid bid/ask quote")
    value = contract.value_per_price_unit_per_lot * contract.lots
    spread = ask - bid
    slip_side = slippage.estimate_per_side()

    if side is Side.BUY:
        entry = ask
        exit_before_slippage = entry + signal.expected_move_price - spread
    else:
        entry = bid
        exit_before_slippage = entry - signal.expected_move_price + spread

    spread_cost = spread * value
    slippage_cost = 2.0 * slip_side * value
    commission = contract.round_trip_commission_account + contract.opening_fee_account
    total_cost = spread_cost + slippage_cost + commission
    gross = signal.expected_move_price * value
    net = gross - total_cost
    reward_to_cost = gross / total_cost if total_cost > 0 else float("inf")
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
