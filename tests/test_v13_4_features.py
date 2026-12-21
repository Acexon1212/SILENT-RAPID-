import numpy as np
import pandas as pd
import pytest

from silent_rapid.v13_4_features import build_v13_4_features


def synthetic_day():
    index = pd.date_range("2024-01-02T00:00:00Z", periods=1440, freq="1min")
    minute = np.arange(1440)
    close = 2000 + 0.003 * minute + 0.25 * np.sin(minute / 11)
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) + 0.08 + 0.03 * (minute % 5)
    low = np.minimum(open_, close) - 0.08 - 0.02 * (minute % 7)
    frame = pd.DataFrame({
        "BID_open": open_, "BID_high": high, "BID_low": low, "BID_close": close,
        "ASK_open": open_ + 0.2, "ASK_high": high + 0.2,
        "ASK_low": low + 0.2, "ASK_close": close + 0.2,
        "Spread": 0.2,
    }, index=index)
    return frame


def test_v13_features_are_causal_and_use_original_session_window():
    features = build_v13_4_features(synthetic_day())
    assert len(features) == 1140
    assert features.index[0] == pd.Timestamp("2024-01-02T01:00:00Z")
    assert features.index[-1] == pd.Timestamp("2024-01-02T19:59:00Z")
    assert (features["M5_BarTime"].dropna() <= features.index[features["M5_BarTime"].notna()]).all()
    assert (features["M15_BarTime"].dropna() <= features.index[features["M15_BarTime"].notna()]).all()
    assert not bool(features.loc["2024-01-02T19:59:00Z", "Tradable8"])
    assert bool(features.loc["2024-01-02T19:58:00Z", "Tradable8"])
    assert features["NewM15"].sum() == 76


def test_m15_high6_uses_only_six_preceding_completed_bars():
    features = build_v13_4_features(synthetic_day())
    time = pd.Timestamp("2024-01-02T03:00:00Z")
    prior = features.loc[features["NewM15"] & (features.index < time), "M15_High"].dropna().tail(6)
    actual = features.loc[time, "M15_High6"]
    assert len(prior) == 6
    assert actual == pytest.approx(prior.max())


def test_candidate_filters_match_frozen_combinations():
    features = build_v13_4_features(synthetic_day())
    assert (features["SELL_A"] == (features["SELL_REJECTION"] & features["SESSION_EMA"])).all()
    assert (features["SELL_B"] == (features["SELL_REJECTION"] & features["SESSION"])).all()
    assert (features["SELL_C"] == (features["SELL_REJECTION"] & features["WICK60"])).all()
    assert (features["SELL_D"] == (features["SELL_REJECTION"] & features["SESSION_RANGE"])).all()
    assert (features["SELL_E"] == (features["SELL_REJECTION"] & features["BELOW_EMA"])).all()
    assert (features["SELL_CONTROL"] == features["SELL_REJECTION"]).all()


def test_v13_features_reject_non_utc_or_incomplete_days():
    frame = synthetic_day()
    frame.index = frame.index.tz_convert("Etc/GMT")
    with pytest.raises(ValueError):
        build_v13_4_features(frame)
    with pytest.raises(ValueError):
        build_v13_4_features(synthetic_day().iloc[:-1])


def test_sell_rejection_requires_sweep_reclaim_wick_and_closed_m15():
    frame = synthetic_day()
    block = pd.date_range("2024-01-02T02:15:00Z", periods=15, freq="1min")
    for j, stamp in enumerate(block):
        open_ = 2000.0 if j == 0 else 1998.0
        frame.loc[stamp, ["BID_open", "BID_high", "BID_low", "BID_close"]] = [
            open_, 2010.0, 1997.0, 1998.0
        ]
        frame.loc[stamp, ["ASK_open", "ASK_high", "ASK_low", "ASK_close"]] = [
            open_ + 0.2, 2010.2, 1997.2, 1998.2
        ]
        frame.loc[stamp, "Spread"] = 0.2
    features = build_v13_4_features(frame)
    signal_time = pd.Timestamp("2024-01-02T02:30:00Z")
    assert bool(features.loc[signal_time, "NewM15"])
    assert features.loc[signal_time, "M15_High"] > features.loc[signal_time, "M15_High6"]
    assert features.loc[signal_time, "M15_Close"] < features.loc[signal_time, "M15_High6"]
    assert features.loc[signal_time, "M15_UpperWick"] >= 0.40
    assert bool(features.loc[signal_time, "M15_Bearish"])
    assert bool(features.loc[signal_time, "SELL_REJECTION"])
