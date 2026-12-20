from dataclasses import dataclass

import pytest

from silent_rapid.models import Tick
from silent_rapid.regime import RegimeTagger, summarize_trades_by_regime


@dataclass
class Trade:
    entry_time_msc: int
    net_pnl: float
    strategy: str = "unknown"


def test_regime_tagger_uses_warmup_then_classifies_spread():
    tagger = RegimeTagger(
        min_observations=3,
        max_observations=20,
        volatility_lookback_ms=1_000,
        activity_window_ms=1_000,
    )
    first = tagger.update(Tick(1_000, 100.0, 100.2))
    second = tagger.update(Tick(1_500, 100.0, 100.2))
    third = tagger.update(Tick(2_000, 100.0, 100.2))
    fourth = tagger.update(Tick(2_500, 100.0, 100.8))

    assert first.spread_bucket == "WARMUP"
    assert second.spread_bucket == "WARMUP"
    assert third.spread_bucket == "WARMUP"
    assert fourth.ready is True
    assert fourth.spread_bucket == "EXTREME"
    assert fourth.session_bucket in {
        "ASIA_EARLY", "EUROPE_MORNING", "EUROPE_US_OVERLAP",
        "US_LATE", "ROLLOVER",
    }


def test_regime_tagger_rejects_out_of_order_ticks():
    tagger = RegimeTagger(min_observations=2)
    tagger.update(Tick(2_000, 100.0, 100.2))
    with pytest.raises(ValueError):
        tagger.update(Tick(1_000, 100.0, 100.2))


def test_trade_attribution_groups_strategy_and_independent_regimes():
    tagger = RegimeTagger(
        min_observations=2,
        volatility_lookback_ms=500,
        activity_window_ms=500,
    )
    snapshots = [
        tagger.update(Tick(1_000, 100.0, 100.2)),
        tagger.update(Tick(2_000, 100.0, 100.2)),
        tagger.update(Tick(3_000, 100.0, 100.2)),
    ]
    trades = [
        Trade(1_500, 1.0, "momentum"),
        Trade(3_100, -0.5, "pullback"),
    ]
    report = summarize_trades_by_regime(trades, snapshots)

    assert report.unclassified_trades == 1
    assert len(report.groups) == 6
    strategy_rows = [row for row in report.groups if row.dimension == "strategy"]
    assert len(strategy_rows) == 2
    strategy_totals = {row.bucket: row.net_pnl for row in strategy_rows}
    assert strategy_totals == {"momentum": 1.0, "pullback": -0.5}
    regime_rows = [row for row in report.groups if row.dimension != "strategy"]
    assert len(regime_rows) == 4
    assert all(row.trades == 1 for row in report.groups)
    assert all(row.net_pnl == pytest.approx(-0.5) for row in regime_rows)
