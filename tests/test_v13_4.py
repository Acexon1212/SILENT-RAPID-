from silent_rapid.v13_4 import (
    CANDIDATES,
    SignalCandidate,
    V13Features,
    select_entry,
)


def features(*, hour=13, high=110, low=100, open_=102, close=104,
             atr=10, m5_close=99, m5_ema9=101, m5_ema20=100,
             m15_ema9=101, m15_ema20=100):
    return V13Features(
        hour, open_, high, low, close, atr,
        m5_close, m5_ema9, m5_ema20, m15_ema9, m15_ema20,
    )


def signal(n, f=None, *, setup=True, affordable=True):
    return SignalCandidate(n, f or features(), setup, affordable)


def test_frozen_v134_candidate_map():
    assert (CANDIDATES["A"].filter_name, CANDIDATES["A"].method, CANDIDATES["A"].rank) == (
        "SESSION_EMA", "ORIGINAL_THIRD", 3
    )
    assert (CANDIDATES["B"].filter_name, CANDIDATES["B"].method) == (
        "SESSION", "ORIGINAL_THIRD"
    )
    assert (CANDIDATES["C"].filter_name, CANDIDATES["C"].method) == (
        "WICK60", "FILTERED_THIRD"
    )
    assert (CANDIDATES["D"].filter_name, CANDIDATES["D"].method) == (
        "SESSION_RANGE", "ORIGINAL_THIRD"
    )
    assert (CANDIDATES["E"].filter_name, CANDIDATES["E"].method) == (
        "BELOW_EMA", "ORIGINAL_THIRD"
    )
    assert (CANDIDATES["CONTROL"].filter_name, CANDIDATES["CONTROL"].method) == (
        "CONTROL", "ORIGINAL_THIRD"
    )


def test_v134_feature_thresholds_and_session_hours():
    f = features(hour=16, high=110, low=100, open_=101, close=103, atr=10)
    assert f.upper_wick_pct == 70.0
    assert f.range_atr == 1.0
    assert f.qualifies("SESSION")
    assert f.qualifies("WICK60")
    assert f.qualifies("SESSION_RANGE")
    assert f.qualifies("SESSION_EMA")
    assert not features(hour=17).qualifies("SESSION")


def test_original_third_ranks_before_filter_and_stops_if_third_fails():
    f_good = features(hour=13)
    f_bad = features(hour=9, high=105, low=100, open_=102, close=104)
    signals = [
        signal(1, f_good),
        signal(2, f_good),
        signal(3, f_bad),
        signal(4, f_good),
    ]
    result = select_entry(CANDIDATES["B"], signals)
    assert result.selected is None
    assert result.examined_executable == 3
    assert result.reason == "THIRD_EXECUTABLE_SIGNAL_FAILED_FILTER"


def test_filtered_third_ranks_only_filter_qualified_signals():
    f_good = features(high=110, low=100, open_=101, close=103)
    f_bad = features(high=105, low=100, open_=102, close=104)
    signals = [
        signal(1, f_bad),
        signal(2, f_good),
        signal(3, f_bad),
        signal(4, f_good),
        signal(5, f_good),
    ]
    result = select_entry(CANDIDATES["C"], signals)
    assert result.selected.timestamp == 5
    assert result.examined_executable == 3
    assert result.reason == "SELECTED_THIRD_FILTERED_SIGNAL"


def test_invalid_or_unaffordable_candidates_do_not_advance_rank():
    f_good = features()
    signals = [
        signal(1, f_good, setup=False),
        signal(2, f_good, affordable=False),
        signal(3, f_good),
        signal(4, f_good),
        signal(5, f_good),
    ]
    result = select_entry(CANDIDATES["CONTROL"], signals)
    assert result.selected.timestamp == 5
    assert result.examined_executable == 3


def test_zero_range_and_invalid_atr_do_not_pass_threshold_filters():
    f = features(high=100, low=100, atr=0)
    assert not f.qualifies("WICK60")
    assert not f.qualifies("SESSION_RANGE")
