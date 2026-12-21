from decimal import Decimal as D
import json

import pytest

from silent_rapid.xauusd.daily_ledger import DailyLedger, load_ledger, save_ledger


def ledger(**overrides):
    values = {
        "broker_day": "2026-12-21",
        "server": "TradewillGlobal-Server",
        "account_login": "123456",
        "symbol": "XAUUSD",
        "starting_equity": D("10"),
        "realized_net": D("0"),
        "trades_today": 0,
        "processed_trade_ids": (),
    }
    values.update(overrides)
    return DailyLedger(**values)


def test_atomic_save_and_load_round_trip(tmp_path):
    path = tmp_path / "state" / "daily.json"
    original = ledger().record_closed_trade("position-1", D("1.25"))
    save_ledger(path, original)
    assert load_ledger(
        path, expected_day="2026-12-21", expected_account_login="123456"
    ) == original
    assert list(path.parent.iterdir()) == [path]


def test_duplicate_closed_trade_is_not_counted_twice():
    original = ledger().record_closed_trade("position-1", D("1"))
    duplicate = original.record_closed_trade("position-1", D("1"))
    assert duplicate == original
    assert duplicate.trades_today == 1
    assert duplicate.realized_net == D("1")


def test_multiple_trade_results_accumulate_net():
    result = ledger().record_closed_trade("p1", D("1.2"))
    result = result.record_closed_trade("p2", D("-0.4"))
    assert result.trades_today == 2
    assert result.realized_net == D("0.8")


def test_day_mismatch_fails_closed(tmp_path):
    path = tmp_path / "daily.json"
    save_ledger(path, ledger())
    with pytest.raises(ValueError, match="day mismatch"):
        load_ledger(path, expected_day="2026-12-22", expected_account_login="123456")


def test_account_mismatch_fails_closed(tmp_path):
    path = tmp_path / "daily.json"
    save_ledger(path, ledger())
    with pytest.raises(ValueError, match="account mismatch"):
        load_ledger(path, expected_day="2026-12-21", expected_account_login="999")


def test_missing_or_corrupt_file_is_not_silently_recreated(tmp_path):
    path = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        load_ledger(path, expected_day="2026-12-21", expected_account_login="123456")
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError, match="unreadable"):
        load_ledger(path, expected_day="2026-12-21", expected_account_login="123456")


def test_unsupported_schema_is_rejected(tmp_path):
    path = tmp_path / "daily.json"
    path.write_text(json.dumps({"schema_version": 999}), encoding="utf-8")
    with pytest.raises(ValueError, match="schema"):
        load_ledger(path, expected_day="2026-12-21", expected_account_login="123456")


@pytest.mark.parametrize(
    "overrides",
    [
        {"server": "wrong"},
        {"symbol": "EURUSD"},
        {"account_login": ""},
        {"starting_equity": D("0")},
        {"starting_equity": D("NaN")},
        {"realized_net": D("Infinity")},
        {"trades_today": -1},
        {"processed_trade_ids": ("p1", "p1")},
        {"trades_today": 1},
    ],
)
def test_invalid_ledger_values_are_rejected(overrides):
    with pytest.raises(ValueError):
        ledger(**overrides)


def test_blank_trade_id_and_nonfinite_result_are_rejected():
    with pytest.raises(ValueError):
        ledger().record_closed_trade(" ", D("1"))
    with pytest.raises(ValueError):
        ledger().record_closed_trade("p1", D("NaN"))
