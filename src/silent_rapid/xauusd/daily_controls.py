"""Fail-closed daily controls for the XAUUSD demo engine.

Pure policy logic only: no broker connection, persistence, or order submission.
The caller must load the day ledger using broker-server date and persist updates
atomically in a later integration layer.
"""
from dataclasses import dataclass
from decimal import Decimal


D = Decimal
EXPECTED_SERVER = "TradewillGlobal-Server"
EXPECTED_SYMBOL = "XAUUSD"


@dataclass(frozen=True)
class DailyRiskState:
    broker_day: str
    starting_equity: Decimal
    current_equity: Decimal
    realized_net: Decimal
    trades_today: int
    open_positions: int


@dataclass(frozen=True)
class EntryDecision:
    allowed: bool
    reason: str


def evaluate_xauusd_entry(
    *,
    server: str,
    is_demo: bool,
    symbol: str,
    terminal_connected: bool,
    algo_trading_allowed: bool,
    state: DailyRiskState,
    daily_loss_limit: Decimal,
    daily_profit_target: Decimal,
    max_trades_per_day: int = 3,
) -> EntryDecision:
    """Return whether a new entry is permitted; any unsafe state blocks it."""
    if server != EXPECTED_SERVER:
        return EntryDecision(False, "REJECT: unexpected broker server")
    if not is_demo:
        return EntryDecision(False, "REJECT: demo account required")
    if symbol != EXPECTED_SYMBOL:
        return EntryDecision(False, "REJECT: XAUUSD symbol required")
    if not terminal_connected:
        return EntryDecision(False, "REJECT: terminal disconnected")
    if not algo_trading_allowed:
        return EntryDecision(False, "REJECT: algorithmic trading disabled")
    if not state.broker_day.strip():
        return EntryDecision(False, "REJECT: broker day key missing")
    if state.starting_equity <= 0 or state.current_equity < 0:
        return EntryDecision(False, "REJECT: invalid equity values")
    if daily_loss_limit <= 0 or daily_profit_target <= 0 or max_trades_per_day <= 0:
        return EntryDecision(False, "REJECT: invalid daily limits")
    if state.trades_today < 0 or state.open_positions < 0:
        return EntryDecision(False, "REJECT: invalid trade counters")
    if state.open_positions >= 1:
        return EntryDecision(False, "REJECT: one-position maximum reached")
    if state.trades_today >= max_trades_per_day:
        return EntryDecision(False, "REJECT: daily trade limit reached")

    equity_drawdown = state.starting_equity - state.current_equity
    if equity_drawdown >= daily_loss_limit:
        return EntryDecision(False, "REJECT: daily equity loss limit reached")
    if state.realized_net >= daily_profit_target:
        return EntryDecision(False, "REJECT: daily net profit target reached")

    return EntryDecision(True, "PASS: daily entry controls")
