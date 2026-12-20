from types import SimpleNamespace

from silent_rapid.models import Side, Tick
from silent_rapid.spread_filter_analysis import build_trade_audit_rows, _percentile


def test_trade_audit_records_actual_entry_spread_and_delay():
    entry_time = 1_800_000_000_200
    tick = Tick(entry_time, 100.0, 100.25)
    trade = SimpleNamespace(
        signal_time_msc=1_800_000_000_000,
        entry_time_msc=entry_time,
        exit_time_msc=entry_time + 500,
        side=Side.BUY,
        entry_fill=100.25,
        exit_fill=100.50,
        exit_reason="TAKE_PROFIT",
        net_pnl=0.10,
        challenge_day="2027-01-01",
    )
    rows = build_trade_audit_rows(
        "EMA", "wait_for_spread", 0.5, [trade], {entry_time: tick}
    )
    assert rows[0]["entry_delay_ms"] == 200
    assert rows[0]["entry_spread"] == 0.25
    assert rows[0]["max_entry_spread"] == "0.500"
    assert rows[0]["side"] == "BUY"


def test_trade_audit_handles_missing_entry_tick():
    trade = SimpleNamespace(
        signal_time_msc=100, entry_time_msc=200, exit_time_msc=300,
        side=Side.SELL, entry_fill=100.0, exit_fill=99.0,
        exit_reason="TAKE_PROFIT", net_pnl=1.0, challenge_day="2027-01-01",
    )
    rows = build_trade_audit_rows("EMA", "first_quote_skip", None, [trade], {})
    assert rows[0]["entry_spread"] == ""
    assert rows[0]["max_entry_spread"] == "NONE"


def test_percentile_interpolates_and_handles_empty_values():
    assert _percentile([0.0, 10.0], 0.5) == 5.0
    assert _percentile([], 0.95) is None
