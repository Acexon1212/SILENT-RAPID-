import pytest

from silent_rapid.challenge import ChallengeStatus, DailyChallenge


def test_daily_challenge_compounds_until_target():
    challenge = DailyChallenge()
    assert challenge.apply_net_pnl(20.0) is ChallengeStatus.ACTIVE
    assert challenge.balance == 30.0
    assert challenge.apply_net_pnl(20.0) is ChallengeStatus.WON
    assert challenge.balance == 50.0
    assert challenge.trades == 2


def test_daily_challenge_fails_only_at_zero():
    challenge = DailyChallenge()
    assert challenge.apply_net_pnl(-9.99) is ChallengeStatus.ACTIVE
    assert challenge.balance == pytest.approx(0.01)
    assert challenge.apply_net_pnl(-1.0) is ChallengeStatus.FAILED
    assert challenge.balance == 0.0


def test_terminal_challenge_cannot_continue():
    challenge = DailyChallenge()
    challenge.apply_net_pnl(40.0)
    with pytest.raises(RuntimeError):
        challenge.apply_net_pnl(1.0)
