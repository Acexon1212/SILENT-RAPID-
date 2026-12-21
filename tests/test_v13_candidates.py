from silent_rapid.v13_candidates import (
    FROZEN_V134,
    select_v134_entry,
    v134_filter_flags,
)


def test_v134_frozen_candidate_map_is_exact():
    assert FROZEN_V134["A"].filter_name == "SESSION_EMA"
    assert FROZEN_V134["B"].filter_name == "SESSION"
    assert FROZEN_V134["C"].filter_name == "WICK60"
    assert FROZEN_V134["C"].method == "FILTERED_THIRD"
    assert FROZEN_V134["D"].filter_name == "SESSION_RANGE"
    assert FROZEN_V134["E"].filter_name == "BELOW_EMA"
    assert FROZEN_V134["CONTROL"].filter_name == "CONTROL"
    assert all(x.rank == 3 and x.side == -1 for x in FROZEN_V134.values())


def test_filter_formulas_match_notebook_source():
    row = {
        "M15_Open": 10.0, "M15_High": 12.0, "M15_Low": 9.0,
        "M15_Close": 9.5, "M15_ATR14": 2.0,
        "M5_EMA9": 11.0, "M5_EMA20": 10.0,
        "M15_EMA9": 11.0, "M15_EMA20": 10.0,
        "M5_Close": 9.0,
    }
    flags = v134_filter_flags(row, 12)
    assert flags["CONTROL"] is True
    assert flags["SESSION"] is True
    assert flags["WICK60"] is True
    assert flags["SESSION_EMA"] is True
    assert flags["SESSION_RANGE"] is True
    assert flags["BELOW_EMA"] is True
    assert v134_filter_flags(row, 17)["SESSION"] is False


def test_original_third_stops_if_third_valid_setup_fails_filter():
    candidate = FROZEN_V134["A"]
    opportunities = [
        (10, True, True, False),  # valid, affordable, not qualifying
        (20, True, True, True),
        (30, True, True, False),  # third valid setup fails filter: stop
        (40, True, True, True),   # must not be considered
    ]
    result = select_v134_entry(candidate, opportunities)
    assert result.selected_index is None
    assert result.valid_affordable_rank == 3
    assert result.reason == "RANK_FILTER_REJECTED"


def test_filtered_third_counts_only_qualifying_setups():
    candidate = FROZEN_V134["C"]
    opportunities = [
        (10, True, True, False),
        (20, True, True),
        (30, False, True, True, True),  # invalid setup
        (40, True, True),
        (50, True, True),
    ]
    result = select_v134_entry(candidate, opportunities)
    assert result.selected_index == 50
    assert result.qualifying_rank == 3


def test_invalid_or_unaffordable_setup_does_not_advance_original_rank():
    candidate = FROZEN_V134["B"]
    opportunities = [
        (10, False, True, True),
        (20, True, False, True),
        (30, True, True),
        (40, True, True),
        (50, True, True),
    ]
    result = select_v134_entry(candidate, opportunities)
    assert result.selected_index == 50
    assert result.valid_affordable_rank == 3
