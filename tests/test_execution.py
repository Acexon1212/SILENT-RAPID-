import pytest

from silent_rapid.execution import ContractSpec, estimate_round_trip
from silent_rapid.models import Side, Signal
from silent_rapid.slippage import SlippageEstimator


def test_buy_uses_ask_and_costs_round_trip():
    slip = SlippageEstimator(fallback_per_side=0.02)
    contract = ContractSpec(20.0, 0.01, 0.15)
    signal = Signal(Side.BUY, expected_move_price=1.0)
    result = estimate_round_trip(Side.BUY, 2650.10, 2650.30, signal, contract, slip)
    assert result.entry_price == 2650.30
    assert result.exit_price_before_slippage == 2651.10
    assert round(result.spread_cost_account, 5) == 0.04
    assert round(result.slippage_cost_account, 5) == 0.008
    assert round(result.total_cost_account, 5) == 0.198
    assert round(result.expected_gross_account, 5) == 0.20
    assert round(result.expected_net_account, 5) == 0.002


def test_btcDana_opening_fee_is_added_once_not_as_round_trip_fee():
    contract = ContractSpec(
        value_per_price_unit_per_lot=100.0,
        lots=0.01,
        round_trip_commission_account=0.0,
        opening_fee_account=0.15,
    )
    result = estimate_round_trip(
        Side.BUY,
        2650.10,
        2650.30,
        Signal(Side.BUY, expected_move_price=0.10),
        contract,
        SlippageEstimator(),
    )
    assert result.commission_account == pytest.approx(0.15)
    assert result.expected_gross_account == pytest.approx(0.10)
    assert result.expected_net_account == pytest.approx(-0.25)


def test_sell_uses_bid_and_exits_at_ask():
    result = estimate_round_trip(
        Side.SELL, 2650.10, 2650.30,
        Signal(Side.SELL, 1.0),
        ContractSpec(20.0, 0.01, 0.0),
        SlippageEstimator(),
    )
    assert result.entry_price == 2650.10
    assert result.exit_price_before_slippage == 2649.30


def test_observed_adverse_slippage_is_side_aware():
    slip = SlippageEstimator()
    assert slip.record(Side.BUY, 2000.10, 2000.14) == pytest.approx(0.04)
    assert slip.record(Side.SELL, 2000.10, 2000.06) == pytest.approx(0.04)
    assert slip.estimate_per_side() == pytest.approx(0.04)
