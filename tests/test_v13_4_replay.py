import numpy as np
import pandas as pd

from silent_rapid.v13_4_replay import (
    CANDIDATES_134,
    NOTEBOOK_BASELINE_134,
    prepare_v13_4_sessions,
    run_v13_4,
)
from silent_rapid.v16_replay import AccountConfig


def make_features(days=1, signals=None, flags=None, atr=10.12):
    signals = signals or {}
    flags = flags or {}
    rows = []
    index = []
    for day_index in range(days):
        day = pd.Timestamp("2024-01-02", tz="UTC") + pd.Timedelta(days=day_index)
        for i in range(1140):
            stamp = day + pd.Timedelta(hours=1, minutes=i)
            index.append(stamp)
            rows.append({
                "BID_open": 2000.0, "BID_high": 2000.3, "BID_low": 1999.7, "BID_close": 2000.0,
                "ASK_open": 2000.2, "ASK_high": 2000.5, "ASK_low": 1999.9, "ASK_close": 2000.2,
                "M5_ATR14": atr,
                "SELL_REJECTION": i in signals.get(day_index, []),
                **{name: flags.get((day_index, i), {}).get(name, True) for name in (
                    "CONTROL", "SESSION", "WICK60", "WICK65", "RANGE", "RSI", "EMA",
                    "BELOW_EMA", "SESSION_WICK", "SESSION_RANGE", "SESSION_RSI",
                    "SESSION_EMA", "SESSION_WICK_RSI",
                )},
            })
    return pd.DataFrame(rows, index=pd.DatetimeIndex(index, name="DecisionTime"))


def test_frozen_v13_4_candidates_and_original_aggregate_baselines():
    assert CANDIDATES_134 == {
        "A": ("SESSION_EMA", "ORIGINAL_THIRD", 3),
        "B": ("SESSION", "ORIGINAL_THIRD", 3),
        "C": ("WICK60", "FILTERED_THIRD", 3),
        "D": ("SESSION_RANGE", "ORIGINAL_THIRD", 3),
        "E": ("BELOW_EMA", "ORIGINAL_THIRD", 3),
        "CONTROL": ("CONTROL", "ORIGINAL_THIRD", 3),
    }
    assert NOTEBOOK_BASELINE_134["CONTROL"]["LEVERAGE"]["final"] == 100.96
    assert NOTEBOOK_BASELINE_134["C"]["FIXED"]["failed"] is True


def test_prepare_sessions_builds_sell_rejection_candidates_only():
    frame = make_features(signals={0: [10, 20]})
    sessions = prepare_v13_4_sessions(frame)
    assert len(sessions) == 1
    assert len(sessions[0][4]) == 2
    assert all(item[1] == -1 for item in sessions[0][4])
    assert sessions[0][4][0][2]["CONTROL"] is True


def test_original_third_counts_affordable_signals_before_filter():
    flags = {
        (0, 0): {"CONTROL": True},
        (0, 1): {"CONTROL": True},
        (0, 2): {"CONTROL": False},
        (0, 3): {"CONTROL": True},
    }
    sessions = prepare_v13_4_sessions(make_features(signals={0: [0, 1, 2, 3]}, flags=flags))
    report, daily, trades = run_v13_4("CONTROL", sessions, "FIXED")
    assert report["Trades"] == 0
    assert daily.iloc[0]["FilteredBeforeEntry"] is True or bool(daily.iloc[0]["FilteredBeforeEntry"])
    assert trades.empty


def test_filtered_third_counts_only_qualifying_signals():
    flags = {
        (0, 0): {"WICK60": False},
        (0, 1): {"WICK60": True},
        (0, 2): {"WICK60": False},
        (0, 3): {"WICK60": True},
        (0, 4): {"WICK60": True},
        (0, 5): {"WICK60": True},
    }
    sessions = prepare_v13_4_sessions(make_features(signals={0: [0, 1, 2, 3, 4, 5]}, flags=flags))
    report, daily, trades = run_v13_4("C", sessions, "FIXED")
    assert report["Trades"] == 1
    assert trades.iloc[0]["EntryIndex"] == 4


def test_daily_target_is_capped_at_30_net_and_one_trade_per_day():
    sessions = prepare_v13_4_sessions(make_features(signals={0: [0, 1, 2]}, atr=10.12))
    # The target is reached on the first post-entry bar; later candidate timestamps are ignored.
    day = sessions[0]
    bars = np.array(day[2], dtype=float)
    bars[3, 6] = 1969.6
    day = (day[0], day[1], bars, day[3], day[4])
    report, daily, trades = run_v13_4("CONTROL", [day], "FIXED")
    assert report["Trades"] == 1
    assert report["DailyTargetAchievements"] == 1
    assert report["FinalBalance"] == 40.0
    assert trades.iloc[0]["Profit"] == 30.0
    assert daily.iloc[0]["Trades"] == 1
    assert report["ReferenceRiskBudgetUSD"] == 0.1
    assert report["ModeledRoundTripCostUSD"] == 0.35
    assert report["CostFloorPctOfStartingBalance"] == 3.5
    assert report["CostFloorExceeds1PctRiskBudget"] is True
    assert report["MinimumStartingBalanceFor1PctCostFloorUSD"] == 35.0
    assert report["MaximumExposureOuncesFor1PctCostFloor"] == 0.28571
    assert report["OnePctRiskCompliance"] == "FAIL"
    assert report["TradesExceeding1PctPlannedRisk"] == 1


def test_prepare_sessions_rejects_incomplete_session_rows():
    frame = make_features().iloc[:-1]
    try:
        prepare_v13_4_sessions(frame)
    except ValueError as exc:
        assert "continuous 01:00" in str(exc)
    else:
        raise AssertionError("incomplete session must be rejected")


def test_v13_4_replay_rejects_changed_official_account_rules():
    import pytest
    sessions = prepare_v13_4_sessions(make_features())
    with pytest.raises(ValueError, match="units must be 1.0"):
        run_v13_4("A", sessions, "FIXED", AccountConfig(units=2.0))
