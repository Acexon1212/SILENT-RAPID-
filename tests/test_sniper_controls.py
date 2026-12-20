from datetime import datetime, timezone

import pytest

from silent_rapid.models import Side
from silent_rapid.sniper_controls import (
    Bar, ControlAction, DailyProfitLock, DailyTradeLimiter,
    generate_sniper_signal, in_session_wat, protective_stop, entry_permission,
)


def ms(y, m, d, h, minute=0):
    return int(datetime(y, m, d, h, minute, tzinfo=timezone.utc).timestamp() * 1000)


def test_daily_profit_lock_triggers_at_first_observed_millisecond_and_latches():
    lock = DailyProfitLock(50.0)
    t0 = ms(2026, 12, 20, 11, 0)
    assert lock.evaluate(t0, 49.99).action is ControlAction.ALLOW
    hit = lock.evaluate(t0 + 1, 50.00)
    assert hit.action is ControlAction.CLOSE_ALL_AND_LOCK
    assert lock.trigger_time_msc == t0 + 1
    assert lock.evaluate(t0 + 2, 51.0).action is ControlAction.BLOCK_ENTRIES


def test_profit_lock_resets_only_on_next_wat_day():
    lock = DailyProfitLock()
    day1 = ms(2026, 12, 20, 23, 0)
    day2 = day1 + 86_400_000
    assert lock.evaluate(day1, 50).action is ControlAction.CLOSE_ALL_AND_LOCK
    assert lock.evaluate(day2, 10).action is ControlAction.ALLOW


def test_session_window_is_1300_to_1700_wat():
    assert not in_session_wat(ms(2026, 12, 20, 11, 59))
    assert in_session_wat(ms(2026, 12, 20, 12, 0))
    assert in_session_wat(ms(2026, 12, 20, 15, 59))
    assert not in_session_wat(ms(2026, 12, 20, 16, 0))


def test_buy_break_even_reserves_opening_fee_and_never_loosens():
    result = protective_stop(
        side=Side.BUY, entry_price=100, current_executable_price=101.40,
        current_stop=99, lots=0.01, value_per_price_unit_per_lot=100,
        opening_fee_per_lot=15, trigger_profit_account=1.25,
    )
    assert result.triggered
    assert result.stop_price == pytest.approx(100.15)
    unchanged = protective_stop(
        side=Side.BUY, entry_price=100, current_executable_price=101,
        current_stop=100.02, lots=0.01, value_per_price_unit_per_lot=100,
        opening_fee_per_lot=15, trigger_profit_account=1.25,
    )
    assert unchanged.stop_price == pytest.approx(100.02)


def test_sell_break_even_and_trailing_stop_tighten_only():
    result = protective_stop(
        side=Side.SELL, entry_price=100, current_executable_price=98.5,
        current_stop=101, lots=0.01, value_per_price_unit_per_lot=100,
        opening_fee_per_lot=15, trigger_profit_account=1.25,
        trailing_distance_price=0.5,
    )
    assert result.triggered
    assert result.stop_price == pytest.approx(99.0)
    assert result.trailing


def test_daily_trade_limiter_caps_at_three_but_never_forces_entries():
    limiter = DailyTradeLimiter(3)
    t0 = ms(2026, 12, 20, 12)
    for _ in range(3):
        assert limiter.can_enter(t0)
        limiter.record_entry(t0)
    assert not limiter.can_enter(t0)
    with pytest.raises(RuntimeError):
        limiter.record_entry(t0)
    assert limiter.can_enter(t0 + 86_400_000)


def test_sniper_returns_no_signal_without_enough_closed_bars():
    assert generate_sniper_signal([], []) is None


def test_sniper_detects_closed_m5_breakout_with_m15_bull_trend():
    start = ms(2026, 12, 20, 12)
    m15 = [Bar(start - (119 - i) * 900_000, 100 + i * .02, 100.2 + i * .02,
               99.9 + i * .02, 100.1 + i * .02) for i in range(120)]
    m5 = [Bar(start + i * 300_000, 100 + i * .01, 100.15 + i * .01,
              99.95 + i * .01, 100.1 + i * .01) for i in range(21)]
    last = m5[-1]
    m5[-1] = Bar(last.time_msc, 101.0, 102.0, 100.9, 101.9)
    signal = generate_sniper_signal(m5, m15)
    assert signal is not None
    assert signal.side is Side.BUY
    assert signal.target_price > signal.entry_reference > signal.stop_price



def test_entry_permission_combines_lock_session_and_daily_cap():
    lock = DailyProfitLock()
    limiter = DailyTradeLimiter(3)
    outside = ms(2026, 12, 20, 11, 30)
    assert entry_permission(outside, 10, lock, limiter) == (
        False, "outside_1300_1700_wat_session"
    )
    inside = ms(2026, 12, 20, 12, 30)
    assert entry_permission(inside, 10, lock, limiter) == (True, "entry_permitted")
    assert entry_permission(inside, 50, lock, limiter) == (
        False, "equity_target_reached"
    )
