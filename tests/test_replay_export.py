import csv

from silent_rapid.backtest import PaperConfig, TradeInstruction, run_backtest
from silent_rapid.models import Side, Tick
from silent_rapid.replay import write_backtest_results


def test_export_writes_real_trade_fields_and_daily_challenge(tmp_path):
    t0 = 1_800_000_000_000
    ticks = [
        Tick(t0, 100.0, 100.1),
        Tick(t0 + 100, 100.0, 100.1),
        Tick(t0 + 200, 100.7, 100.8),
    ]
    signals = [
        TradeInstruction(t0, Side.BUY, 0.3, 0.5, 1.0, strategy="test_strategy")
    ]
    result = run_backtest(ticks, signals, PaperConfig(1.0, 0.02))
    trades_path = tmp_path / "completed.csv"
    daily_path = tmp_path / "daily.csv"

    write_backtest_results(result, trades_path, daily_path)

    with trades_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert int(rows[0]["entry_time_msc"]) == result.trades[0].entry_time_msc
    assert float(rows[0]["net_pnl"]) == result.trades[0].net_pnl
    assert rows[0]["strategy"] == "test_strategy"

    with daily_path.open(newline="", encoding="utf-8") as handle:
        daily = list(csv.DictReader(handle))
    assert daily[0]["status"] == "UNRESOLVED"
    assert float(daily[0]["ending_balance"]) == result.daily[0].ending_balance
