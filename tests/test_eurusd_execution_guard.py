from decimal import Decimal as D

import pytest

from silent_rapid.eurusd.execution_guard import (
    RuntimeAccount,
    RuntimeSymbol,
    TradeBlocked,
    size_position,
    validate_runtime_identity,
)


def account(**overrides):
    values = dict(
        server="TradewillGlobal-Server",
        trade_mode="DEMO",
        symbol="EURUSD",
        account_currency="USD",
        connected=True,
        terminal_trade_allowed=True,
        expert_trade_allowed=True,
    )
    values.update(overrides)
    return RuntimeAccount(**values)


def symbol(**overrides):
    values = dict(
        contract_size=D("100000"),
        tick_size=D("0.00001"),
        tick_value_loss=D("1.00"),
        volume_min=D("0.01"),
        volume_max=D("100"),
        volume_step=D("0.01"),
        point=D("0.00001"),
        stops_level_points=10,
        freeze_level_points=0,
    )
    values.update(overrides)
    return RuntimeSymbol(**values)


def test_exact_demo_identity_passes():
    validate_runtime_identity(account(), "123456", "123456")


@pytest.mark.parametrize(
    "override",
    [
        {"server": "Other-Server"},
        {"trade_mode": "REAL"},
        {"symbol": "GBPUSD"},
        {"account_currency": "NGN"},
        {"connected": False},
        {"terminal_trade_allowed": False},
        {"expert_trade_allowed": False},
    ],
)
def test_identity_mismatch_fails_closed(override):
    with pytest.raises(TradeBlocked):
        validate_runtime_identity(account(**override), "123456", "123456")


def test_wrong_login_fails_closed():
    with pytest.raises(TradeBlocked, match="login"):
        validate_runtime_identity(account(), "123456", "654321")


def test_volume_is_floored_to_step_and_stays_inside_risk_budget():
    # 20 pip stop: 0.00020 / 0.00001 = 20 ticks, $1/tick/lot.
    # $0.25 risk allows 0.0125 lots; floor to 0.01, never round to 0.02.
    result = size_position(
        risk_budget=D("0.25"),
        stop_distance_price=D("0.00020"),
        spec=symbol(),
        free_margin=D("100"),
        margin_required_per_lot=D("1000"),
    )
    assert result.volume == D("0.01")
    assert result.estimated_stop_loss == D("0.20")
    assert result.estimated_stop_loss <= result.risk_budget


def test_rejects_when_minimum_lot_exceeds_risk_budget():
    with pytest.raises(TradeBlocked, match="minimum broker volume"):
        size_position(
            risk_budget=D("0.10"),
            stop_distance_price=D("0.00020"),
            spec=symbol(),
            free_margin=D("100"),
            margin_required_per_lot=D("1000"),
        )


def test_rejects_too_close_stop():
    with pytest.raises(TradeBlocked, match="minimum stop"):
        size_position(
            risk_budget=D("1"),
            stop_distance_price=D("0.00005"),
            spec=symbol(),
            free_margin=D("100"),
            margin_required_per_lot=D("1000"),
        )


def test_rejects_insufficient_margin_headroom():
    with pytest.raises(TradeBlocked, match="margin"):
        size_position(
            risk_budget=D("1"),
            stop_distance_price=D("0.00020"),
            spec=symbol(),
            free_margin=D("0.01"),
            margin_required_per_lot=D("1000"),
        )


def test_rejects_invalid_broker_volume_increment():
    with pytest.raises(TradeBlocked, match="volume step"):
        size_position(
            risk_budget=D("1"),
            stop_distance_price=D("0.00020"),
            spec=symbol(volume_step=D("0")),
            free_margin=D("100"),
            margin_required_per_lot=D("1000"),
        )
