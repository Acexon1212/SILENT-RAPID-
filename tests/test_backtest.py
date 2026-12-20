from datetime import datetime, timezone

import pytest

from silent_rapid.backtest import (PaperConfig, TradeInstruction, build_sniper_instructions, run_backtest, run_sniper_backtest)
from silent_rapid.sniper_controls import Bar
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
    assert result.daily[0].status == "WON_EQUITY_LOCK"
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



def test_equity_profit_lock_closes_open_position_and_blocks_rest_of_wat_day():
    t0 = int(datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.1),
        Tick(t0 + 200, 140.3, 140.4),
        Tick(t0 + 300, 140.3, 140.4),
    ]
    signals = [
        TradeInstruction(t0, Side.BUY, 1.0, 100.0, 0.01, strategy="sniper"),
        TradeInstruction(t0 + 250, Side.BUY, 1.0, 2.0, 0.01, strategy="sniper"),
    ]
    result = run_backtest(
        ticks, signals,
        PaperConfig(
            value_per_price_unit_per_lot=100.0,
            round_trip_commission_per_lot=0.0,
            opening_fee_per_lot=15.0,
            starting_balance=10.0,
            target_balance=50.0,
        ),
    )
    assert len(result.trades) == 1
    assert result.trades[0].exit_reason == "DAILY_PROFIT_LOCK"
    assert result.daily[0].status == "WON_EQUITY_LOCK"
    assert result.daily[0].ending_balance >= 50.0
    assert result.skipped_signals == 0  # blocked signal remains unconsumed after the lock


def test_backtest_enforces_configured_wat_session_and_daily_entry_cap():
    t0 = int(datetime(2027, 1, 5, 11, 59, tzinfo=timezone.utc).timestamp() * 1000)
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.1),
        Tick(t0 + 60_000, 100.0, 100.1),  # 13:00 WAT
        Tick(t0 + 60_100, 100.0, 100.1),
        Tick(t0 + 60_200, 101.0, 101.1),
        Tick(t0 + 60_300, 101.0, 101.1),
    ]
    signals = [
        TradeInstruction(t0, Side.BUY, 0.2, 0.5, 0.01),
        TradeInstruction(t0 + 60_050, Side.BUY, 0.2, 0.5, 0.01),
    ]
    result = run_backtest(
        ticks, signals,
        PaperConfig(
            100.0, 0.0, session_start_hour_wat=13, session_end_hour_wat=17,
            max_trades_per_day=1,
        ),
    )
    assert len(result.trades) == 1
    assert result.trades[0].signal_time_msc == t0 + 60_050
    assert result.skipped_signals == 1


def test_break_even_stop_is_activated_after_net_profit_trigger():
    t0 = int(datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.1),
        Tick(t0 + 200, 101.5, 101.6),
        Tick(t0 + 300, 100.2, 100.3),
    ]
    result = run_backtest(
        ticks,
        [TradeInstruction(t0, Side.BUY, 1.0, 10.0, 0.01)],
        PaperConfig(
            100.0, 0.0, opening_fee_per_lot=15.0,
            break_even_trigger_account=1.25,
        ),
    )
    assert len(result.trades) == 1
    assert result.trades[0].exit_reason == "STOP_LOSS"
    # The stop protected the opening fee, but the next quote gapped below it.
    assert result.trades[0].net_pnl < 0



def test_closed_candle_m15_m5_pipeline_builds_causal_sniper_instruction():
    t0 = int(datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    m15 = [
        Bar(t0 - (119 - i) * 900_000, 100 + i * 0.1, 100.2 + i * 0.1,
            99.8 + i * 0.1, 100 + i * 0.1)
        for i in range(120)
    ]
    m5 = [
        Bar(t0 - (20 - i) * 300_000, 100.0, 100.5, 99.5, 100.0)
        for i in range(20)
    ]
    m5.append(Bar(t0, 100.2, 101.6, 100.1, 101.5))
    instructions = build_sniper_instructions(m5, m15, lots=0.01)
    assert len(instructions) == 1
    signal = instructions[0]
    assert signal.signal_time_msc == t0
    assert signal.side is Side.BUY
    assert signal.strategy == "M15_TREND_M5_BREAKOUT"
    assert signal.stop_distance > 0
    assert signal.target_distance > signal.stop_distance
    assert signal.lots == pytest.approx(0.01)


def test_sniper_pipeline_requires_full_m15_ema50_warmup():
    t0 = int(datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    m15 = [
        Bar(t0 - (49 - i) * 900_000, 100 + i, 101 + i, 99 + i, 100 + i)
        for i in range(50)
    ]
    m5 = [
        Bar(t0 - (20 - i) * 300_000, 100.0, 100.5, 99.5, 100.0)
        for i in range(20)
    ]
    m5.append(Bar(t0, 100.2, 101.6, 100.1, 101.5))
    assert build_sniper_instructions(m5, m15) == ()



def test_max_risk_gate_rejects_trade_that_exceeds_one_percent_budget():
    t0 = int(datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    ticks = [Tick(t0, 100.0, 100.1), Tick(t0 + 500, 100.0, 100.1)]
    result = run_backtest(
        ticks,
        [TradeInstruction(t0, Side.BUY, 2.0, 3.6, 0.01)],
        PaperConfig(
            value_per_price_unit_per_lot=100.0,
            round_trip_commission_per_lot=0.0,
            opening_fee_per_lot=15.0,
            max_risk_per_trade_fraction=0.01,
        ),
    )
    assert result.trades == ()
    assert result.skipped_signals == 1
    assert result.risk_rejected_signals == 1
    assert result.daily[0].ending_balance == 10.0


def test_daily_drawdown_lock_closes_position_and_blocks_further_entries():
    t0 = int(datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.1),
        Tick(t0 + 200, 99.7, 99.8),
        Tick(t0 + 300, 99.7, 99.8),
    ]
    signals = [
        TradeInstruction(t0, Side.BUY, 5.0, 10.0, 0.01),
        TradeInstruction(t0 + 250, Side.BUY, 1.0, 2.0, 0.01),
    ]
    result = run_backtest(
        ticks,
        signals,
        PaperConfig(
            100.0, 0.0, starting_balance=10.0, target_balance=50.0,
            max_daily_drawdown_fraction=0.02,
        ),
    )
    assert len(result.trades) == 1
    assert result.trades[0].exit_reason == "DAILY_DRAWDOWN_LOCK"
    assert result.daily[0].status == "DAILY_DRAWDOWN_LOCK"
    assert result.skipped_signals == 0



def test_integrated_sniper_runner_enforces_minimum_lot_risk_budget():
    t0 = int(datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    m15 = [
        Bar(t0 - (119 - i) * 900_000, 100 + i * 0.1, 100.2 + i * 0.1,
            99.8 + i * 0.1, 100 + i * 0.1)
        for i in range(120)
    ]
    m5 = [
        Bar(t0 - (20 - i) * 300_000, 100.0, 100.5, 99.5, 100.0)
        for i in range(20)
    ]
    m5.append(Bar(t0, 100.2, 101.6, 100.1, 101.5))
    ticks = [Tick(t0, 100.0, 100.1), Tick(t0 + 500, 100.0, 100.1)]
    result = run_sniper_backtest(
        ticks, m5, m15,
        PaperConfig(100.0, 0.0, opening_fee_per_lot=15.0),
        lots=0.01,
    )
    assert result.trades == ()
    assert result.risk_rejected_signals == 1
    assert result.daily[0].ending_balance == 10.0
