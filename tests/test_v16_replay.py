from datetime import datetime, timedelta, timezone

import pytest

from silent_rapid.v16_replay import (
    AccountConfig, CANDIDATES, Session, build_ranked_schedules, run_frozen,
)


def make_session(date, schedules, *, count=4, spread=0.2, buy=2000.0, sell=1999.8, bars=None):
    if bars is None:
        # Flat market; the session closes at entry price, so fees make this a loss.
        bars = [[2000.0, 2000.0, 2000.0, 2000.0,
                 2000.2, 2000.2, 2000.2, 2000.2] for _ in range(count)]
    times = [datetime(2024, 1, 2, tzinfo=timezone.utc) + timedelta(minutes=i)
             for i in range(count)]
    return Session(date, bars, times, [spread] * count,
                   [buy] * count, [sell] * count, schedules)


def test_frozen_candidate_definitions_are_exact():
    assert (CANDIDATES["F"].window, CANDIDATES["F"].side,
            CANDIDATES["F"].rank, CANDIDATES["F"].stop,
            CANDIDATES["F"].target, CANDIDATES["F"].loss_policy) == (
                "H15", -1, 2, 1.5, 30.0, "CONTINUE")
    assert (CANDIDATES["G"].window, CANDIDATES["G"].side,
            CANDIDATES["G"].rank, CANDIDATES["G"].stop,
            CANDIDATES["G"].target, CANDIDATES["G"].loss_policy) == (
                "H02", -1, 4, 3.5, 15.0, "ONE_LOSS")
    assert (CANDIDATES["H"].window, CANDIDATES["H"].side,
            CANDIDATES["H"].rank, CANDIDATES["H"].stop,
            CANDIDATES["H"].target, CANDIDATES["H"].loss_policy) == (
                "ALL", -1, 4, 3.5, 30.0, "ONE_LOSS")


def test_schedule_builder_uses_prior_only_ranges_and_15m_deduplication():
    times = [datetime(2024, 1, 2, 1, 0, tzinfo=timezone.utc) + timedelta(minutes=i)
             for i in range(180)]
    highs = [10.5] * len(times)
    lows = [9.5] * len(times)
    # Several eligible indices in the same 15-minute block must yield one.
    eligible = [61, 62, 75, 76, 91, 106, 121, 136]
    schedules = build_ranked_schedules(times, highs, lows, eligible)
    assert schedules[("H02", 1)] == [61]
    assert schedules[("H02", 2)] == [75]
    assert schedules[("H02", 3)] == [91]
    assert schedules[("H02", 4)] == [106]
    assert schedules[("H15", 1)] == []


def test_daily_target_locks_new_entries_and_equity_carries_forward():
    cfg = AccountConfig(entry_fee=0, exit_fee=0, exit_slippage=0,
                        entry_slippage=0, max_spread=1)
    # SELL entry at 99.8; next bar ask low reaches 69.8, realizing +30.
    bars = [
        [100, 100, 100, 100, 100.2, 100.2, 100.2, 100.2],
        [70, 70, 70, 70, 70.2, 70.2, 69.8, 70.2],
        [100, 100, 100, 100, 100.2, 100.2, 100.2, 100.2],
    ]
    schedules = {("H15", 2): [0, 2]}
    s1 = make_session("2024-01-02", schedules, count=3, spread=0.2,
                      sell=100.0, bars=bars)
    s2 = make_session("2024-01-03", {("H15", 2): []}, count=3)
    candidate = CANDIDATES["F"]
    result = run_frozen(candidate, [s1, s2], config=cfg, detailed=True)
    assert result["trades"] == 1
    assert result["target_days"] == 1
    assert result["final"] == pytest.approx(40.0)
    assert result["daily"][1]["start"] == pytest.approx(40.0)


def test_one_loss_policy_stops_candidate_g_for_that_day():
    cfg = AccountConfig(entry_fee=0, exit_fee=0, exit_slippage=0,
                        entry_slippage=0, max_spread=1)
    # SELL is stopped when BID high rises 3.5 above entry.
    bars = [
        [100, 100, 100, 100, 100.2, 100.2, 100.2, 100.2],
        [100, 104, 100, 103, 100.2, 104.2, 100.2, 103.2],
        [100, 100, 100, 100, 100.2, 100.2, 100.2, 100.2],
    ]
    schedules = {("H02", 4): [0, 2]}
    s = make_session("2024-01-02", schedules, count=3, spread=0.2,
                     sell=100.0, bars=bars)
    result = run_frozen(CANDIDATES["G"], [s], config=cfg, detailed=True)
    assert result["trades"] == 1
    assert result["trade_log"][0]["exit_reason"] == "SL"
    assert result["daily"][0]["traded"] is True


def test_invalid_margin_mode_rejected():
    with pytest.raises(ValueError):
        run_frozen(CANDIDATES["F"], [], margin_mode="RESET_EACH_DAY")
