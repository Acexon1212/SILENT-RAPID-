from decimal import Decimal as D

import pytest

from silent_rapid.xauusd.affordability import GoldCostModel, quote_xauusd_volume


def test_minimum_lot_fee_alone_blocks_ten_dollar_one_percent_budget():
    # Illustrative BtcDana reference only: $15 per lot round-turn is NOT
    # assumed; this test models a $15 opening charge as the entire cost input.
    costs = GoldCostModel(
        tick_size=D("0.01"),
        tick_value_per_lot=D("1"),
        min_volume=D("0.01"),
        volume_step=D("0.01"),
        commission_round_turn_per_lot=D("15"),
    )
    quote = quote_xauusd_volume(
        risk_budget=D("0.10"),
        stop_distance_price=D("1.00"),
        costs=costs,
    )
    assert not quote.allowed
    assert quote.volume == D("0")
    assert quote.estimated_loss == D("0.16")
    assert "minimum volume" in quote.reason


def test_volume_is_floored_and_costs_are_included():
    costs = GoldCostModel(
        tick_size=D("0.01"),
        tick_value_per_lot=D("1"),
        min_volume=D("0.01"),
        volume_step=D("0.01"),
        commission_round_turn_per_lot=D("0.02"),
        spread_price=D("0.02"),
        slippage_round_turn_price=D("0.01"),
    )
    quote = quote_xauusd_volume(
        risk_budget=D("1.00"),
        stop_distance_price=D("0.10"),
        costs=costs,
    )
    assert quote.allowed
    assert quote.volume == D("0.07")
    assert quote.estimated_loss <= D("1.00")


def test_rejects_invalid_broker_specification():
    costs = GoldCostModel(
        tick_size=D("0"),
        tick_value_per_lot=D("1"),
        min_volume=D("0.01"),
        volume_step=D("0.01"),
    )
    with pytest.raises(ValueError):
        quote_xauusd_volume(
            risk_budget=D("1"),
            stop_distance_price=D("1"),
            costs=costs,
        )


def test_never_rounds_up_to_minimum_volume():
    costs = GoldCostModel(
        tick_size=D("0.01"),
        tick_value_per_lot=D("1"),
        min_volume=D("0.01"),
        volume_step=D("0.01"),
        commission_round_turn_per_lot=D("0.20"),
    )
    quote = quote_xauusd_volume(
        risk_budget=D("0.10"),
        stop_distance_price=D("0.01"),
        costs=costs,
    )
    assert not quote.allowed
    assert quote.volume == D("0")


def test_negative_cost_inputs_are_rejected():
    costs = GoldCostModel(
        tick_size=D("0.01"),
        tick_value_per_lot=D("1"),
        min_volume=D("0.01"),
        volume_step=D("0.01"),
        spread_price=D("-0.01"),
    )
    with pytest.raises(ValueError):
        quote_xauusd_volume(
            risk_budget=D("1"),
            stop_distance_price=D("1"),
            costs=costs,
        )
