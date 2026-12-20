from datetime import datetime, timezone

import pytest

from silent_rapid.backtest import (
    PaperConfig,
    build_pullback_reclaim_instructions,
    run_pullback_reclaim_backtest,
)
from silent_rapid.models import Side, Tick
from silent_rapid.sniper_controls import Bar


def _ms(y=2027, m=1, d=5, h=12):
    return int(datetime(y, m, d, h, tzinfo=timezone.utc).timestamp() * 1000)


def _trend_bars():
    t0 = _ms()
    m15 = [
        Bar(t0 - (119 - i) * 900_000, 100 + i * .1, 100.2 + i * .1,
            99.8 + i * .1, 100 + i * .1)
        for i in range(120)
    ]
    m5 = [
        Bar(t0 - (70 - i) * 300_000, 100 + i * .1, 100.15 + i * .1,
            99.95 + i * .1, 100 + i * .1)
        for i in range(71)
    ]
    # A sharp pullback below EMA20, followed by a closed bullish reclaim.
    m5[69] = Bar(m5[69].time_msc, 106.0, 106.1, 104.8, 105.0)
    m5[70] = Bar(m5[70].time_msc, 105.0, 108.0, 104.9, 107.5)
    return m5, m15


def test_pullback_reclaim_generates_causal_buy_instruction():
    m5, m15 = _trend_bars()
    result = build_pullback_reclaim_instructions(m5, m15)
    assert len(result) == 1
    signal = result[0]
    assert signal.side is Side.BUY
    assert signal.strategy == "M15_M5_PULLBACK_RECLAIM"
    assert signal.target_distance == pytest.approx(signal.stop_distance * 1.5)
    assert signal.stop_distance > 0


def test_pullback_reclaim_requires_m15_warmup():
    m5, m15 = _trend_bars()
    assert build_pullback_reclaim_instructions(m5, m15[:50]) == ()


def test_pullback_reclaim_is_not_affected_by_future_bars():
    m5, m15 = _trend_bars()
    before = build_pullback_reclaim_instructions(m5, m15)
    future = Bar(m5[-1].time_msc + 300_000, 107.5, 109.0, 107.0, 108.5)
    after = build_pullback_reclaim_instructions(m5 + [future], m15)
    assert before == after[:len(before)]


def test_pullback_runner_enforces_minimum_lot_risk_gate():
    m5, m15 = _trend_bars()
    t0 = m5[-1].time_msc
    ticks = [Tick(t0, 107.0, 107.1), Tick(t0 + 500, 107.0, 107.1)]
    result = run_pullback_reclaim_backtest(
        ticks, m5, m15,
        PaperConfig(100.0, 0.0, opening_fee_per_lot=15.0),
        lots=0.01,
    )
    assert result.trades == ()
    assert result.risk_rejected_signals == 1
    assert result.daily[0].ending_balance == 10.0


def test_pullback_builder_rejects_non_chronological_candles():
    m5, m15 = _trend_bars()
    with pytest.raises(ValueError, match="chronological"):
        build_pullback_reclaim_instructions([m5[1], m5[0]], m15)
