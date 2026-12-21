"""Explicit EUR/USD trading-cost arithmetic; all inputs are scenario values."""
from dataclasses import dataclass
from decimal import Decimal

D = Decimal


@dataclass(frozen=True)
class ExecutionCosts:
    spread_pips: Decimal
    commission_per_lot_round_trip_usd: Decimal
    slippage_pips_per_side: Decimal

    def __post_init__(self):
        if min(self.spread_pips, self.commission_per_lot_round_trip_usd,
               self.slippage_pips_per_side) < 0:
            raise ValueError("execution costs cannot be negative")


def estimated_round_trip_cost_usd(lots: Decimal, costs: ExecutionCosts,
                                  contract_size: Decimal = D("100000"),
                                  pip_size: Decimal = D("0.0001")) -> Decimal:
    if lots <= 0:
        raise ValueError("lots must be positive")
    pip_value = lots * contract_size * pip_size
    spread_cost = pip_value * costs.spread_pips
    slippage_cost = pip_value * costs.slippage_pips_per_side * 2
    commission = lots * costs.commission_per_lot_round_trip_usd
    return spread_cost + slippage_cost + commission


def net_pnl_after_costs(gross_pnl_usd: Decimal, lots: Decimal,
                        costs: ExecutionCosts) -> Decimal:
    return gross_pnl_usd - estimated_round_trip_cost_usd(lots, costs)
