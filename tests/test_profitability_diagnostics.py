import pytest

from silent_rapid.profitability_diagnostics import daily_profitability_diagnostics


def test_no_trade_days_remain_in_daily_target_denominator():
    result = daily_profitability_diagnostics([0.0, 35.0, 0.0, -2.0], 30.0)
    assert result["sessions"] == 4
    assert result["target_days"] == 1
    assert result["missed_target_days"] == 3
    assert result["target_hit_rate_pct"] == 25.0
    assert result["profitable_days"] == 1


def test_bootstrap_is_reproducible_and_reports_weak_sample_grade():
    daily = [2.0, -1.0, 0.0, 4.0, -3.0, 31.0, 0.0, -2.0]
    first = daily_profitability_diagnostics(daily, 30.0, seed=77)
    second = daily_profitability_diagnostics(daily, 30.0, seed=77)
    assert first == second
    assert first["evidence_grade"] == "INSUFFICIENT_SESSIONS"
    assert first["bootstrap"]["method"] == "CIRCULAR_MOVING_BLOCK"
    assert len(first["target_hit_rate_ci95_pct"]) == 2


def test_longest_consecutive_loss_days():
    result = daily_profitability_diagnostics([-1, -2, 0, -3, -4, -5], 30)
    assert result["longest_consecutive_loss_days"] == 3


@pytest.mark.parametrize(
    "daily,target,kwargs",
    [
        ([], 30, {}),
        ([1, float("nan")], 30, {}),
        ([1], 0, {}),
        ([1], 30, {"block_length": 2}),
        ([1], 30, {"bootstrap_replicates": 99}),
    ],
)
def test_rejects_invalid_diagnostic_inputs(daily, target, kwargs):
    with pytest.raises(ValueError):
        daily_profitability_diagnostics(daily, target, **kwargs)

def test_zero_target_hits_still_have_nonzero_wilson_uncertainty():
    result = daily_profitability_diagnostics([0.0] * 242, 30.0)
    lower, upper = result["target_hit_rate_wilson95_pct"]
    assert lower == 0.0
    assert upper > 0.0
    assert result["target_hit_rate_ci95_pct"] == [0.0, 0.0]
    assert "Independent Bernoulli" in result["target_hit_rate_wilson_assumption"]


def test_post_failure_sessions_are_counted_as_zero_calendar_days():
    result = daily_profitability_diagnostics(
        [-1.0, 0.0, 0.0, 0.0], 30.0, observed_sessions=1
    )
    assert result["sessions"] == 4
    assert result["observed_sessions"] == 1
    assert result["post_failure_zero_days"] == 3
    assert result["target_days"] == 0
    assert result["missed_target_days"] == 4
    assert result["observed_target_hit_rate_pct"] == 0.0
    assert result["mean_daily_net"] == -0.25
