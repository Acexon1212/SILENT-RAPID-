from decimal import Decimal as D

from silent_rapid.xauusd.daily_controls import DailyRiskState, evaluate_xauusd_entry


def state(**overrides):
    values = {
        "broker_day": "2026-12-21",
        "starting_equity": D("100"),
        "current_equity": D("100"),
        "realized_net": D("0"),
        "trades_today": 0,
        "open_positions": 0,
    }
    values.update(overrides)
    return DailyRiskState(**values)


def evaluate(**overrides):
    args = {
        "server": "TradewillGlobal-Server",
        "is_demo": True,
        "symbol": "XAUUSD",
        "terminal_connected": True,
        "algo_trading_allowed": True,
        "state": state(),
        "daily_loss_limit": D("2"),
        "daily_profit_target": D("30"),
        "max_trades_per_day": 3,
    }
    args.update(overrides)
    return evaluate_xauusd_entry(**args)


def test_valid_demo_state_allows_entry():
    assert evaluate().allowed


def test_wrong_server_live_account_and_wrong_symbol_fail_closed():
    assert not evaluate(server="Other-Server").allowed
    assert not evaluate(is_demo=False).allowed
    assert not evaluate(symbol="EURUSD").allowed


def test_disconnected_or_disabled_terminal_blocks_entry():
    assert not evaluate(terminal_connected=False).allowed
    assert not evaluate(algo_trading_allowed=False).allowed


def test_one_open_position_maximum():
    result = evaluate(state=state(open_positions=1))
    assert not result.allowed
    assert "one-position" in result.reason


def test_daily_trade_limit_blocks_new_entries():
    result = evaluate(state=state(trades_today=3))
    assert not result.allowed
    assert "trade limit" in result.reason


def test_daily_loss_limit_uses_start_of_day_equity():
    result = evaluate(state=state(current_equity=D("98")))
    assert not result.allowed
    assert "loss limit" in result.reason


def test_daily_profit_target_stops_new_entries():
    result = evaluate(state=state(realized_net=D("30")))
    assert not result.allowed
    assert "profit target" in result.reason


def test_missing_day_key_and_invalid_limits_fail_closed():
    assert not evaluate(state=state(broker_day="")).allowed
    assert not evaluate(daily_loss_limit=D("0")).allowed


def test_negative_trade_counters_fail_closed():
    assert not evaluate(state=state(trades_today=-1)).allowed
