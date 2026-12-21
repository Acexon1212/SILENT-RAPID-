"""Read-only TradeWill MT5 DEMO XAUUSD specification and affordability probe."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

EXPECTED_SERVER = "TradewillGlobal-Server"
EXPECTED_SYMBOL = "XAUUSD"
REFERENCE_EQUITY = 10.0
RISK_FRACTION = 0.01
STOP_DISTANCE_PRICE = 2.00
ADVERSE_SLIPPAGE_PER_SIDE = 0.02
OPENING_FEE_PER_LOT = 15.00  # Provisional BtcDana-equivalent assumption; verify with TradeWill.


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
            print(json.dumps({"status": "MT5_INITIALIZE_FAILED", "error": str(mt5.last_error())}))
            return 5

        account = mt5.account_info()
        if account is None:
            print(json.dumps({"status": "BLOCKED_NO_ACCOUNT_INFO"}))
            return 6
        if int(account.login) != login:
            print(json.dumps({"status": "BLOCKED_LOGIN_MISMATCH"}))
            return 7
        if str(account.server) != EXPECTED_SERVER:
            print(json.dumps({"status": "BLOCKED_SERVER_MISMATCH"}))
            return 8
        if int(account.trade_mode) != mt5.ACCOUNT_TRADE_MODE_DEMO:
            print(json.dumps({"status": "BLOCKED_NOT_DEMO"}))
            return 9
        if str(account.currency) != "USD":
            print(json.dumps({"status": "BLOCKED_ACCOUNT_CURRENCY", "currency": str(account.currency)}))
            return 10

        symbol = mt5.symbol_info(EXPECTED_SYMBOL)
        if symbol is None:
            print(json.dumps({"status": "XAUUSD_SYMBOL_NOT_FOUND", "requested_symbol": EXPECTED_SYMBOL}))
            return 11
        if not symbol.visible and not mt5.symbol_select(EXPECTED_SYMBOL, True):
            print(json.dumps({"status": "XAUUSD_SYMBOL_SELECT_FAILED"}))
            return 12
        symbol = mt5.symbol_info(EXPECTED_SYMBOL)
        tick = mt5.symbol_info_tick(EXPECTED_SYMBOL)
        if symbol is None or tick is None or tick.ask <= tick.bid or tick.bid <= 0:
            print(json.dumps({"status": "BLOCKED_INVALID_SYMBOL_OR_QUOTE"}))
            return 13
        if symbol.volume_min <= 0 or symbol.volume_step <= 0 or symbol.point <= 0:
            print(json.dumps({"status": "BLOCKED_INVALID_BROKER_VOLUME_OR_POINT"}))
            return 14

        volume = float(symbol.volume_min)
        risk_budget = REFERENCE_EQUITY * RISK_FRACTION
        buy_open = float(tick.ask) + ADVERSE_SLIPPAGE_PER_SIDE
        buy_stop = float(tick.ask) - STOP_DISTANCE_PRICE - ADVERSE_SLIPPAGE_PER_SIDE
        sell_open = float(tick.bid) - ADVERSE_SLIPPAGE_PER_SIDE
        sell_stop = float(tick.bid) + STOP_DISTANCE_PRICE + ADVERSE_SLIPPAGE_PER_SIDE

        buy_profit = mt5.order_calc_profit(
            mt5.ORDER_TYPE_BUY, EXPECTED_SYMBOL, volume, buy_open, buy_stop
        )
        sell_profit = mt5.order_calc_profit(
            mt5.ORDER_TYPE_SELL, EXPECTED_SYMBOL, volume, sell_open, sell_stop
        )
        margin = mt5.order_calc_margin(
            mt5.ORDER_TYPE_BUY, EXPECTED_SYMBOL, volume, float(tick.ask)
        )

        def risk_case(profit_value: float | None) -> dict[str, float | str | None]:
            if profit_value is None:
                return {"status": "CALCULATION_FAILED", "profit": None}
            price_loss = max(0.0, -float(profit_value))
            fee = OPENING_FEE_PER_LOT * volume
            total = price_loss + fee
            return {
                "gross_price_loss_including_slippage": round(price_loss, 6),
                "assumed_opening_fee": round(fee, 6),
                "estimated_total_risk": round(total, 6),
                "risk_budget": round(risk_budget, 6),
                "decision": "WITHIN_BUDGET" if total <= risk_budget else "REJECT",
            }

        report = {
            "programme": "SILENT RAPID",
            "status": "CONNECTED_DEMO_READ_ONLY",
            "mode": "READ_ONLY_NO_ORDERS",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "account": {
                "server": str(account.server),
                "trade_mode": "DEMO",
                "currency": str(account.currency),
                "leverage": int(account.leverage),
            },
            "symbol": {
                "name": str(symbol.name),
                "description": str(symbol.description),
                "digits": int(symbol.digits),
                "point": float(symbol.point),
                "contract_size": float(symbol.trade_contract_size),
                "tick_size": float(symbol.trade_tick_size),
                "tick_value": float(symbol.trade_tick_value),
                "tick_value_profit": float(symbol.trade_tick_value_profit),
                "tick_value_loss": float(symbol.trade_tick_value_loss),
                "volume_min": float(symbol.volume_min),
                "volume_max": float(symbol.volume_max),
                "volume_step": float(symbol.volume_step),
                "stops_level_points": int(symbol.trade_stops_level),
                "freeze_level_points": int(symbol.trade_freeze_level),
                "margin_initial": float(symbol.margin_initial),
                "currency_base": str(symbol.currency_base),
                "currency_profit": str(symbol.currency_profit),
                "currency_margin": str(symbol.currency_margin),
                "filling_mode": int(symbol.filling_mode),
                "trade_mode": int(symbol.trade_mode),
                "swap_long": float(symbol.swap_long),
                "swap_short": float(symbol.swap_short),
                "swap_mode": int(symbol.swap_mode),
                "calculation_mode": int(symbol.trade_calc_mode),
                "execution_mode": int(symbol.trade_exemode),
            },
            "quote": {
                "bid": float(tick.bid),
                "ask": float(tick.ask),
                "spread_price": round(float(tick.ask - tick.bid), 8),
                "spread_points": round((tick.ask - tick.bid) / symbol.point, 2),
                "time": int(tick.time),
            },
            "hypothetical_minimum_volume_risk": {
                "reference_equity": REFERENCE_EQUITY,
                "risk_fraction": RISK_FRACTION,
                "stop_distance_price": STOP_DISTANCE_PRICE,
                "adverse_slippage_per_side": ADVERSE_SLIPPAGE_PER_SIDE,
                "assumed_opening_fee_per_lot": OPENING_FEE_PER_LOT,
                "minimum_volume": volume,
                "buy": risk_case(buy_profit),
                "sell": risk_case(sell_profit),
                "estimated_buy_margin": None if margin is None else float(margin),
                "note": "Fee and slippage inputs are assumptions, not verified TradeWill charges. OrderCalcProfit/OrderCalcMargin are hypothetical estimates.",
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
