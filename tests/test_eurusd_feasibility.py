from decimal import Decimal as D

import pytest

from silent_rapid.eurusd.costs import ExecutionCosts
from silent_rapid.eurusd.feasibility import (
    required_gross_pips_for_net_target,
    target_partition_scenarios,
)


def test_required_pips_includes_all_round_trip_costs():
    costs = ExecutionCosts(D("1"), D("7"), D("0.2"))
    # 0.01 lot has $0.10/pip; costs are $0.21, so $30.21 / $0.10.
    result = required_gross_pips_for_net_target(D("30"), D("0.01"), costs)
    assert result == D("302.1")


def test_partition_scenarios_are_explicit_and_cost_aware():
    costs = ExecutionCosts(D("1"), D("7"), D("0.2"))
    rows = target_partition_scenarios(
        D("30"), D("0.01"), costs, partitions=(1, 2, 3)
    )
    assert [row["trades"] for row in rows] == [1, 2, 3]
    assert rows[0]["net_target_per_trade_usd"] == D("30")
    assert rows[1]["net_target_per_trade_usd"] == D("15")
    assert rows[0]["total_round_trip_cost_usd"] == D("0.210000")
    assert rows[2]["total_round_trip_cost_usd"] == D("0.630000")


def test_invalid_target_partition_inputs_are_rejected():
    costs = ExecutionCosts(D("1"), D("7"), D("0.2"))
    with pytest.raises(ValueError):
        required_gross_pips_for_net_target(D("0"), D("0.01"), costs)
    with pytest.raises(ValueError):
        target_partition_scenarios(D("30"), D("0.01"), costs, partitions=(1, 0))