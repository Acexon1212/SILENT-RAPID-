"""Transparent EUR/USD arithmetic; Decimal avoids binary-float money drift."""
from decimal import Decimal
from typing import Optional

D = Decimal


def pip_value_usd(lots: Decimal, contract_size: Decimal = D("100000"),
                  pip_size: Decimal = D("0.0001")) -> Decimal:
    if lots <= 0 or contract_size <= 0 or pip_size <= 0:
        raise ValueError("lots, contract_size and pip_size must be positive")
    return lots * contract_size * pip_size


def required_margin_usd(lots: Decimal, eurusd_price: Decimal, leverage: int,
                        contract_size: Decimal = D("100000")) -> Decimal:
    """Notional/leverage approximation specified for USD-quoted EURUSD.

    Broker margin currency, conversion, dynamic multipliers and stop-out rules
    can change the actual requirement; validate against broker OrderCalcMargin.
    """
    if lots <= 0 or eurusd_price <= 0 or leverage <= 0 or contract_size <= 0:
        raise ValueError("all inputs must be positive")
    return lots * contract_size * eurusd_price / D(leverage)


def affordability(balance_usd: Decimal, lots: Decimal, eurusd_price: Decimal,
                  leverage: int, free_margin_usd: Optional[Decimal] = None,
                  contract_size: Decimal = D("100000")) -> dict:
    if balance_usd < 0:
        raise ValueError("balance cannot be negative")
    margin = required_margin_usd(lots, eurusd_price, leverage, contract_size)
    available = balance_usd if free_margin_usd is None else free_margin_usd
    if available < 0:
        raise ValueError("free margin cannot be negative")
    return {
        "required_margin_usd": margin,
        "available_margin_usd": available,
        "affordable": margin <= available,
        "margin_headroom_usd": available - margin,
    }
