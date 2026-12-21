"""Transparent target-partition arithmetic for EURUSD feasibility research.

These are deterministic scenario calculations, not market observations or
evidence that a target can be reached in live execution.
"""
from decimal import Decimal

from .costs import ExecutionCosts, estimated_round_trip_cost_usd
from .maths import pip_value_usd

D = Decimal

TARGET_PARTITIONS = (1, 2, 3, 4, 5, 6, 10, 15, 30)


def required_gross_pips_for_net_target(
    net_target_usd: Decimal,
    lots: Decimal,
    costs: ExecutionCosts,
    contract_size: Decimal = D("100000"),
    pip_size: Decimal = D("0.0001"),
) -> Decimal:
    """Gross favorable pips required to net the target after one round trip."""
    if net_target_usd <= 0:
        raise ValueError("net target must be positive")
    pip_usd = pip_value_usd(lots, contract_size, pip_size)
    round_trip_cost = estimated_round_trip_cost_usd(
        lots, costs, contract_size, pip_size
    )
    return (net_target_usd + round_trip_cost) / pip_usd


def target_partition_scenarios(
    net_daily_target_usd: Decimal,
    lots: Decimal,
    costs: ExecutionCosts,
    partitions: tuple[int, ...] = TARGET_PARTITIONS,
) -> list[dict]:
    """Return equal-net-target partitions with per-trade cost-aware pip needs."""
    if net_daily_target_usd <= 0 or lots <= 0:
        raise ValueError("target and lots must be positive")
    if not partitions or any(count <= 0 for count in partitions):
        raise ValueError("partitions must contain positive trade counts")
    rows = []
    for count in partitions:
        per_trade_net = net_daily_target_usd / D(count)
        per_trade_pips = required_gross_pips_for_net_target(
            per_trade_net, lots, costs
        )
        round_trip_cost = estimated_round_trip_cost_usd(lots, costs)
        rows.append({
            "trades": count,
            "net_target_per_trade_usd": per_trade_net,
            "gross_pips_per_trade": per_trade_pips,
            "total_gross_pips": per_trade_pips * count,
            "round_trip_cost_per_trade_usd": round_trip_cost,
            "total_round_trip_cost_usd": round_trip_cost * count,
        })
    return rows