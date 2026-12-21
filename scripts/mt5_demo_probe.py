"""Read-only TradeWill MT5 demo identity and EURUSD specification probe.

This script never calls order_send and has no order-execution code.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone


EXPECTED_SERVER = "TradewillGlobal-Server"
EXPECTED_SYMBOL = "EURUSD"


def validate_demo_identity(account, expected_login: int, expected_server: str,
                           demo_mode: int) -> None:
    """Fail closed unless the connected account is exactly the expected demo."""
    if account is None:
        raise RuntimeError("MT5 account_info returned no account")
    if int(account.login) != expected_login:
        raise RuntimeError("Connected MT5 login does not match configured demo login")
    if str(account.server) != expected_server or expected_server != EXPECTED_SERVER:
        raise RuntimeError("Connected MT5 server is not the allow-listed TradeWill demo server")
    if int(account.trade_mode) != demo_mode:
        raise RuntimeError("Account is not classified by MT5 as DEMO; refusing to continue")
    if not bool(account.trade_allowed):
        raise RuntimeError("Trading is disabled by the terminal/account (read-only probe aborted)")


def main() -> int:
    required = ("MT5_LOGIN", "MT5_PASSWORD", "MT5_SERVER")
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        print(json.dumps({"status": "BLOCKED_MISSING_SECRETS", "missing": missing}))
        return 2

    if os.environ["MT5_SERVER"] != EXPECTED_SERVER:
        print(json.dumps({"status": "BLOCKED_SERVER_NOT_ALLOWLISTED"}))
        return 3

    try:
        login = int(os.environ["MT5_LOGIN"])
    except ValueError:
        print(json.dumps({"status": "BLOCKED_INVALID_LOGIN"}))
        return 4

    import MetaTrader5 as mt5

    terminal_path = os.environ.get("MT5_TERMINAL_PATH", r"C:\mt5\terminal64.exe")
    try:
        if not mt5.initialize(
            terminal_path,
            login=login,
            password=os.environ["MT5_PASSWORD"],
            server=EXPECTED_SERVER,
            timeout=60_000,
            portable=True,
        ):
            print(json.dumps({
                "status": "MT5_INITIALIZE_FAILED",
                "error": str(mt5.last_error()),
            }))
            return 5

        account = mt5.account_info()
        validate_demo_identity(
            account, login, EXPECTED_SERVER, mt5.ACCOUNT_TRADE_MODE_DEMO
        )
        symbol = mt5.symbol_info(EXPECTED_SYMBOL)
        if symbol is None:
            print(json.dumps({
                "status": "EURUSD_SYMBOL_NOT_FOUND",
                "account_verified": "DEMO",
                "server": EXPECTED_SERVER,
            }))
            return 6

        if not symbol.visible and not mt5.symbol_select(EXPECTED_SYMBOL, True):
            print(json.dumps({"status": "EURUSD_SYMBOL_SELECT_FAILED"}))
            return 7

        symbol = mt5.symbol_info(EXPECTED_SYMBOL)
        tick = mt5.symbol_info_tick(EXPECTED_SYMBOL)
        report = {
            "programme": "SILENT RAPID",
            "mode": "READ_ONLY_DEMO_DIAGNOSTIC",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "CONNECTED_DEMO_READ_ONLY",
            "account": {
                "login_last_four": str(account.login)[-4:],
                "server": str(account.server),
                "trade_mode": "DEMO",
                "currency": str(account.currency),
                "leverage": int(account.leverage),
                "balance": float(account.balance),
                "equity": float(account.equity),
                "margin": float(account.margin),
                "margin_free": float(account.margin_free),
                "margin_level": float(account.margin_level or 0),
            },
            "symbol": {
                "name": str(symbol.name),
                "description": str(symbol.description),
                "digits": int(symbol.digits),
                "point": float(symbol.point),
                "contract_size": float(symbol.trade_contract_size),
                "tick_size": float(symbol.trade_tick_size),
                "tick_value": float(symbol.trade_tick_value),
                "volume_min": float(symbol.volume_min),
                "volume_max": float(symbol.volume_max),
                "volume_step": float(symbol.volume_step),
                "stops_level_points": int(symbol.trade_stops_level),
                "margin_initial": float(symbol.margin_initial),
                "currency_base": str(symbol.currency_base),
                "currency_profit": str(symbol.currency_profit),
                "currency_margin": str(symbol.currency_margin),
                "filling_mode": int(symbol.filling_mode),
                "trade_mode": int(symbol.trade_mode),
            },
            "quote": None if tick is None else {
                "bid": float(tick.bid),
                "ask": float(tick.ask),
                "spread_points": round((tick.ask - tick.bid) / symbol.point, 2),
                "time": int(tick.time),
            },
            "execution": "NOT_IMPLEMENTED",
            "order_submission": "PROHIBITED",
        }
        print(json.dumps(report, indent=2))
        return 0
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    sys.exit(main())
