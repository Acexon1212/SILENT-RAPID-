from decimal import Decimal as D
import pytest

from silent_rapid.eurusd.objective import DailyObjectiveChallenge


def test_required_progression_and_continuous_balance():
    challenge = DailyObjectiveChallenge()
    for day in range(1, 4):
        challenge.record_day(f"2026-01-0{day}", D("30"), traded=True)
    assert challenge.balance == D("100")
    assert challenge.status == "ACTIVE"
    assert challenge.target_days == 3
    assert challenge.achievement_rate == D("1")


def test_no_trade_or_below_target_permanently_fails_but_research_continues():
    challenge = DailyObjectiveChallenge()
    challenge.record_day("2026-01-01", D("30"), traded=True)
    challenge.record_day("2026-01-02", D("0"), traded=False)
    assert challenge.status == "FAILED"
    assert challenge.missed_days == 1
    # Continue the same account after failure; never restore PASS/ACTIVE.
    challenge.record_day("2026-01-03", D("35"), traded=True)
    assert challenge.balance == D("75")
    assert challenge.status == "FAILED"
    assert challenge.target_days == 2
    assert challenge.achievement_rate == D(2) / D(3)


def test_missing_data_is_not_scored_as_pass_fail_or_no_trade():
    challenge = DailyObjectiveChallenge()
    challenge.record_day("2026-01-01", data_complete=False)
    assert challenge.missing_data_days == 1
    assert challenge.required_valid_days == 0
    assert challenge.status == "ACTIVE"
    assert challenge.balance == D("10")


def test_non_chronological_sessions_are_rejected():
    challenge = DailyObjectiveChallenge()
    challenge.record_day("2026-01-02", D("30"))
    with pytest.raises(ValueError):
        challenge.record_day("2026-01-01", D("30"))
