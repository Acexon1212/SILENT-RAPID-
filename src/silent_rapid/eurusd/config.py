"""EUR/USD configuration with explicit separation of assumptions and verified facts."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

D = Decimal


@dataclass(frozen=True)
class EURUSDConfig:
    instrument: str = "EURUSD"
    starting_balance_usd: Decimal = D("10")
    daily_net_target_usd: Decimal = D("30")
    target_day_rate_low: Decimal = D("0.50")
    target_day_rate_high: Decimal = D("0.70")
    pip_size: Decimal = D("0.0001")
    contract_size: Decimal = D("100000")
    leverage_scenarios: tuple[int, ...] = (100, 200, 500, 1000, 2000)
    primary_leverage: int = 500
    lot_scenarios: tuple[Decimal, ...] = tuple(map(D, ("0.01", "0.02", "0.03", "0.04", "0.05", "0.06", "0.08", "0.10")))


@dataclass(frozen=True)
class BrokerSpecification:
    """Only populate fields from current, account-specific broker evidence.

    None means unknown/unverified; it must never be silently replaced by a
    generic EUR/USD convention in a broker-valid result.
    """
    broker: str = "BTCDana"
    symbol: Optional[str] = None
    account_currency: Optional[str] = None
    contract_size: Optional[Decimal] = None
    tick_size: Optional[Decimal] = None
    tick_value: Optional[Decimal] = None
    minimum_lot: Optional[Decimal] = None
    maximum_lot: Optional[Decimal] = None
    lot_step: Optional[Decimal] = None
    commission_per_lot_side: Optional[Decimal] = None
    leverage: Optional[int] = None
    stop_out_percent: Optional[Decimal] = None
    margin_currency: Optional[str] = None
    trading_hours: Optional[str] = None
    evidence_note: str = "UNVERIFIED — obtain exact EUR/USD account specification"
