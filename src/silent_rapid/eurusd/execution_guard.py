"""Fail-closed broker-spec validation and risk-based volume sizing.

This module is a deterministic pre-trade guard. It does not connect to a broker
or submit orders. Runtime MT5 values must be supplied by the terminal adapter.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR

D = Decimal


class TradeBlocked(ValueError):
    """A proposed trade cannot safely pass the pre-trade checks."""


@dataclass(frozen=True)
class RuntimeAccount:
    server: str
    trade_mode: str
    symbol: str
    account_currency: str
    connected: bool
    terminal_trade_allowed: bool
    expert_trade_allowed: bool


@dataclass(frozen=True)
class RuntimeSymbol:
    contract_size: Decimal
    tick_size: Decimal
    tick_value_loss: Decimal
    volume_min: Decimal
    volume_max: Decimal
    volume_step: Decimal
    point: Decimal
    stops_level_points: int
    freeze_level_points: int


@dataclass(frozen=True)
class RiskDecision:
    accepted: bool
    volume: Decimal
    risk_budget: Decimal
    estimated_stop_loss: Decimal
    reason: str


def validate_runtime_identity(account: RuntimeAccount, expected_login: str,
                              actual_login: str,
                              expected_server: str = "TradewillGlobal-Server",
                              expected_symbol: str = "EURUSD") -> None:
    """Reject every account/connection that is not the exact intended demo."""
    if not account.connected:
        raise TradeBlocked("MT5 terminal is disconnected")
    if account.server != expected_server:
        raise TradeBlocked("broker server is not allow-listed")
    if account.trade_mode != "DEMO":
        raise TradeBlocked("account is not a demo account")
    if not expected_login or actual_login != expected_login:
        raise TradeBlocked("account login does not match configured demo login")
    if account.symbol != expected_symbol:
        raise TradeBlocked("symbol does not match the approved instrument")
    if account.account_currency != "USD":
        raise TradeBlocked("account currency is not verified as USD")
    if not account.terminal_trade_allowed or not account.expert_trade_allowed:
        raise TradeBlocked("terminal or Expert Advisor trading permission is disabled")


def validate_symbol_spec(spec: RuntimeSymbol) -> None:
    positive = {
        "contract size": spec.contract_size,
        "tick size": spec.tick_size,
        "tick value (loss)": spec.tick_value_loss,
        "minimum volume": spec.volume_min,
        "maximum volume": spec.volume_max,
        "volume step": spec.volume_step,
        "point": spec.point,
    }
    for label, value in positive.items():
        if value <= 0:
            raise TradeBlocked(f"invalid broker {label}")
    if spec.volume_max < spec.volume_min:
        raise TradeBlocked("broker maximum volume is below minimum volume")
    if spec.stops_level_points < 0 or spec.freeze_level_points < 0:
        raise TradeBlocked("invalid broker stop/freeze level")


def size_position(risk_budget: Decimal, stop_distance_price: Decimal,
                  spec: RuntimeSymbol, free_margin: Decimal,
                  margin_required_per_lot: Decimal,
                  max_margin_fraction: Decimal = D("0.50")) -> RiskDecision:
    """Floor to broker volume step; never round up to minimum lot.

    tick_value_loss is the account-currency loss for one lot per tick_size.
    The adapter must convert values into the account currency before calling.
    """
    validate_symbol_spec(spec)
    if risk_budget <= 0 or stop_distance_price <= 0:
        raise TradeBlocked("risk budget and stop distance must be positive")
    if free_margin <= 0 or margin_required_per_lot <= 0:
        raise TradeBlocked("free margin and margin estimate must be positive")
    if not (D("0") < max_margin_fraction <= D("1")):
        raise TradeBlocked("invalid maximum margin fraction")

    minimum_stop = D(spec.stops_level_points) * spec.point
    if stop_distance_price < minimum_stop:
        raise TradeBlocked("stop distance is inside broker minimum stop level")

    loss_per_lot = (stop_distance_price / spec.tick_size) * spec.tick_value_loss
    if loss_per_lot <= 0:
        raise TradeBlocked("calculated stop loss per lot is invalid")

    raw_volume = risk_budget / loss_per_lot
    steps = (raw_volume / spec.volume_step).to_integral_value(rounding=ROUND_FLOOR)
    volume = steps * spec.volume_step
    if volume < spec.volume_min:
        raise TradeBlocked("minimum broker volume would exceed the risk budget")
    if volume > spec.volume_max:
        volume = (spec.volume_max / spec.volume_step).to_integral_value(
            rounding=ROUND_FLOOR
        ) * spec.volume_step

    estimated_loss = volume * loss_per_lot
    if estimated_loss > risk_budget:
        raise TradeBlocked("rounded volume exceeds the configured risk budget")

    margin_required = volume * margin_required_per_lot
    if margin_required > free_margin * max_margin_fraction:
        raise TradeBlocked("required margin exceeds the permitted free-margin fraction")

    return RiskDecision(
        accepted=True,
        volume=volume,
        risk_budget=risk_budget,
        estimated_stop_loss=estimated_loss,
        reason="PASS — broker volume, stop risk and margin constraints satisfied",
    )
