import pytest

from silent_rapid.backtest import PaperTradeResult
from silent_rapid.diagnostics import diagnose_trades, summarize_diagnostics
from silent_rapid.models import Side, Tick


def _trade():
    return PaperTradeResult(
        signal_time_msc=1000, entry_time_msc=1100, exit_time_msc=1300,
        side=Side.BUY, entry_fill=100.12, exit_fill=100.30, lots=0.01,
        gross_pnl=0.18, commission=0.15, net_pnl=0.03,
        exit_reason="TAKE_PROFIT", strategy="test", challenge_day="2026-01-01",
        balance_after=10.03,
    )


def test_diagnose_trade_uses_executable_exit_side_and_calculates_excursions():
    ticks = [
        Tick(1000, 100.00, 100.10),
        Tick(1100, 100.00, 100.12),
        Tick(1200, 100.25, 100.35),
        Tick(1300, 100.30, 100.40),
    ]
    result = diagnose_trades(ticks, [_trade()], value_per_price_unit_per_lot=100)
    item = result[0]
    assert item.entry_spread == pytest.approx(0.12)
    assert item.exit_spread == pytest.approx(0.10)
    assert item.max_favourable_excursion_price == pytest.approx(0.18)
    assert item.max_adverse_excursion_price == pytest.approx(0.12)
    assert item.max_favourable_excursion_account == pytest.approx(0.18)


def test_summary_reports_expectancy_profit_factor_and_drawdown():
    diagnostics = [
        type("D", (), {"strategy":"s", "net_pnl":2.0, "hold_ms":100})(),
        type("D", (), {"strategy":"s", "net_pnl":-1.0, "hold_ms":300})(),
    ]
    summary = summarize_diagnostics(diagnostics)[0]
    assert summary.trades == 2
    assert summary.net_pnl == 1.0
    assert summary.expectancy == 0.5
    assert summary.profit_factor == 2.0
    assert summary.max_drawdown == 1.0
    assert summary.average_hold_ms == 200
