from decimal import Decimal as D

import pytest

from silent_rapid.eurusd.account import ContinuousAccount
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
    challenge.record_day("2026-01-02", D("30"), traded=True)
    with pytest.raises(ValueError):
        challenge.record_day("2026-01-01", D("30"), traded=True)


def test_account_ledger_is_scored_without_manual_pnl_entry():
    challenge = DailyObjectiveChallenge()
    account = ContinuousAccount()
    account.open_position("BUY", D("0.01"), D("1.1000"), D("0.10"), "09:00")
    account.close_position(D("1.1030"), D("3.00"), D("0.10"), "09:15")
    record = challenge.record_account_day("2026-01-01", account)
    assert record["net_realized_pnl"] == "2.80"
    assert record["target_hit"] is False
    assert challenge.balance == account.balance == D("12.80")
    assert challenge.status == "FAILED"


def test_account_cannot_be_scored_with_open_position():
    challenge = DailyObjectiveChallenge()
    account = ContinuousAccount()
    account.open_position("BUY", D("0.01"), D("1.1000"), D("0.10"), "09:00")
    with pytest.raises(ValueError, match="close all positions"):
        challenge.record_account_day("2026-01-01", account)


def test_no_trade_account_day_is_a_missed_target():
    challenge = DailyObjectiveChallenge()
    account = ContinuousAccount()
    record = challenge.record_account_day("2026-01-01", account)
    assert record["traded"] is False
    assert record["target_hit"] is False
    assert challenge.status == "FAILED"


def test_no_trade_day_cannot_claim_profit():
    challenge = DailyObjectiveChallenge()
    with pytest.raises(ValueError, match="no-trade session"):
        challenge.record_day("2026-01-01", D("30"), traded=False)
