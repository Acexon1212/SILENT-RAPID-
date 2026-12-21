from decimal import Decimal as D
import pytest

from silent_rapid.eurusd import pip_value_usd, required_margin_usd, affordability
from silent_rapid.eurusd.account import ContinuousAccount


def test_standard_eurusd_pip_value():
    assert pip_value_usd(D("1.00")) == D("10.0000")
    assert pip_value_usd(D("0.01")) == D("0.100000")


def test_margin_scenarios_are_monotonic():
    values = [required_margin_usd(D("0.01"), D("1.10"), lev) for lev in (100, 200, 500, 1000, 2000)]
    assert values == sorted(values, reverse=True)
    assert values[0] == D("11.0000")


def test_affordability_rejects_unaffordable_position():
    result = affordability(D("10"), D("0.01"), D("1.10"), 100)
    assert result["affordable"] is False
    assert result["required_margin_usd"] == D("11.0000")


def test_continuous_balance_carries_forward_and_target_locks():
    account = ContinuousAccount()
    account.open_position("BUY", D("0.01"), D("1.1000"), D("0.02"), "2026-01-01T10:00:00Z")
    net = account.close_position(D("1.1032"), D("32.02"), D("2"), "2026-01-01T10:05:00Z")
    assert net == D("30.00")
    assert account.daily_realized_net == D("30.00")
    assert account.balance == D("40.00")
    assert account.stopped_for_day is True
    with pytest.raises(ValueError):
        account.open_position("SELL", D("0.01"), D("1.1030"), D("0"), "later")
    account.begin_next_day()
    assert account.balance == D("40.00")
    assert account.daily_realized_net == D("0")


def test_one_position_and_no_overnight():
    account = ContinuousAccount()
    account.open_position("SELL", D("0.01"), D("1.1"), D("0"), "t0")
    with pytest.raises(ValueError):
        account.open_position("BUY", D("0.01"), D("1.1"), D("0"), "t1")
    with pytest.raises(ValueError):
        account.begin_next_day()
