from datetime import datetime, timezone

import pytest

from silent_rapid.backtest import PaperConfig, TradeInstruction, run_backtest
from silent_rapid.models import Side, Tick


def test_buy_trade_uses_ask_entry_and_bid_exit_with_costs():
    t0 = 1_800_000_000_000
    ticks = [
        Tick(t0, 100.00, 100.10),
        Tick(t0 + 100, 100.02, 100.12),
        Tick(t0 + 200, 100.70, 100.80),
    ]
    signals = [TradeInstruction(t0, Side.BUY, 0.30, 0.50, 1.0)]
    result = run_backtest(
        ticks, signals,
        PaperConfig(
            value_per_price_unit_per_lot=1.0,
            round_trip_commission_per_lot=0.02,
            adverse_slippage_per_side=0.01,
        ),
    )
    trade = result.trades[0]
    assert trade.entry_fill == pytest.approx(100.13)
    assert trade.exit_fill == pytest.approx(100.69)
    assert trade.exit_reason == "TAKE_PROFIT"
    assert trade.net_pnl == pytest.approx(0.54)


def test_btcDana_standard_opening_fee_is_charged_once_per_lot():
    t0 = 1_800_000_000_000
    ticks = [
        Tick(t0, 100.00, 100.10),
        Tick(t0 + 100, 100.02, 100.12),
        Tick(t0 + 200, 100.70, 100.80),
    ]
    result = run_backtest(
        ticks,
        [TradeInstruction(t0, Side.BUY, 0.30, 0.50, 0.01)],
        PaperConfig(
            value_per_price_unit_per_lot=100.0,
            round_trip_commission_per_lot=0.0,
            opening_fee_per_lot=15.0,
        ),
    )
    trade = result.trades[0]
    assert trade.commission == pytest.approx(0.15)
    assert trade.net_pnl == pytest.approx(0.43)


def test_sell_trade_uses_bid_entry_and_ask_exit():
    t0 = 1_800_000_000_000
    ticks = [
        Tick(t0, 100.00, 100.10),
        Tick(t0 + 100, 99.98, 100.08),
        Tick(t0 + 200, 99.30, 99.40),
    ]
    result = run_backtest(
        ticks,
        [TradeInstruction(t0, Side.SELL, 0.30, 0.50, 1.0)],
        PaperConfig(1.0, 0.0),
    )
    trade = result.trades[0]
    assert trade.entry_fill == pytest.approx(99.98)
    assert trade.exit_fill == pytest.approx(99.40)
    assert trade.exit_reason == "TAKE_PROFIT"
    assert trade.net_pnl == pytest.approx(0.58)


def test_challenge_stops_after_target_and_restarts_next_wat_day():
    day1 = int(datetime(2027, 1, 1, 23, 1, tzinfo=timezone.utc).timestamp() * 1000)
    day2 = int(datetime(2027, 1, 2, 23, 1, tzinfo=timezone.utc).timestamp() * 1000)
    ticks = [
        Tick(day1, 100.0, 100.1),
        Tick(day1 + 100, 100.0, 100.1),
        Tick(day1 + 200, 106.0, 106.1),
        Tick(day1 + 300, 106.0, 106.1),
        Tick(day2, 100.0, 100.0),
        Tick(day2 + 100, 100.0, 100.0),
    ]
    signals = [
        TradeInstruction(day1, Side.BUY, 1.0, 5.0, 1.0),
        TradeInstruction(day1 + 250, Side.BUY, 1.0, 5.0, 1.0),
        TradeInstruction(day2, Side.BUY, 1.0, 5.0, 1.0),
    ]
    result = run_backtest(
        ticks, signals,
        PaperConfig(10.0, 0.0, starting_balance=10.0, target_balance=50.0),
    )
    assert result.daily[0].status == "WON"
    assert result.daily[0].ending_balance >= 50.0
    assert result.daily[1].status == "UNRESOLVED"
    assert result.daily[1].ending_balance == 10.0
    assert result.skipped_signals >= 1


def test_incomplete_day_is_reported_as_unresolved():
    t0 = int(datetime(2027, 1, 3, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    result = run_backtest(
        [Tick(t0, 100.0, 100.1)],
        [],
        PaperConfig(1.0, 0.0),
    )
    assert result.daily[0].status == "UNRESOLVED"
    assert result.daily[0].ending_balance == 10.0


def test_rejects_non_chronological_ticks():
    t0 = 1_800_000_000_000
    with pytest.raises(ValueError, match="chronological"):
        run_backtest(
            [Tick(t0 + 1, 100.0, 100.1), Tick(t0, 100.0, 100.1)],
            [],
            PaperConfig(1.0, 0.0),
        )


def test_max_entry_spread_filter_skips_wide_quote_without_opening_position():
    t0 = 1_800_000_000_000
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.8),  # spread 0.80: reject
        Tick(t0 + 200, 100.0, 100.2),  # spread 0.20: next signal can enter
        Tick(t0 + 300, 100.7, 100.8),
    ]
    signals = [
        TradeInstruction(t0, Side.BUY, 0.3, 0.5, 1.0),
        TradeInstruction(t0 + 150, Side.BUY, 0.3, 0.5, 1.0),
    ]
    result = run_backtest(
        ticks, signals, PaperConfig(1.0, 0.0, max_entry_spread=0.5)
    )
    assert len(result.trades) == 1
    assert result.trades[0].signal_time_msc == t0 + 150
    assert result.trades[0].entry_fill == pytest.approx(100.2)
    assert result.skipped_signals == 1



def test_spread_filter_can_wait_for_acceptable_quote_within_entry_window():
    t0 = 1_800_000_000_000
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.8),  # too wide: keep signal pending
        Tick(t0 + 200, 100.0, 100.2),  # acceptable: enter here
        Tick(t0 + 300, 100.7, 100.8),
    ]
    signals = [TradeInstruction(t0, Side.BUY, 0.3, 0.5, 1.0)]
    result = run_backtest(
        ticks,
        signals,
        PaperConfig(
            1.0, 0.0, max_entry_spread=0.5,
            max_entry_wait_ms=500, wait_for_entry_spread=True,
        ),
    )
    assert len(result.trades) == 1
    assert result.trades[0].entry_time_msc == t0 + 200
    assert result.trades[0].entry_fill == pytest.approx(100.2)
    assert result.skipped_signals == 0


def test_spread_filter_wait_expires_without_entry():
    t0 = 1_800_000_000_000
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.8),
        Tick(t0 + 700, 100.0, 100.2),
    ]
    signals = [TradeInstruction(t0, Side.BUY, 0.3, 0.5, 1.0)]
    result = run_backtest(
        ticks,
        signals,
        PaperConfig(
            1.0, 0.0, max_entry_spread=0.5,
            max_entry_wait_ms=500, wait_for_entry_spread=True,
        ),
    )
    assert result.trades == ()
    assert result.skipped_signals == 1


def test_max_entry_spread_must_be_positive():
    with pytest.raises(ValueError, match="max_entry_spread"):
        run_backtest([], [], PaperConfig(1.0, 0.0, max_entry_spread=0.0))
