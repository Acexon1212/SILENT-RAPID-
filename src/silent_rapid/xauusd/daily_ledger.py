"""Atomic, single-writer daily ledger for XAUUSD demo risk controls.

This is local Python infrastructure for tests/research. It is not wired to MT5.
The caller must supply broker-server date and reconciled broker values. A day
change is never inferred or reset automatically.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import tempfile


D = Decimal
SCHEMA_VERSION = 1
EXPECTED_SERVER = "TradewillGlobal-Server"
EXPECTED_SYMBOL = "XAUUSD"


@dataclass(frozen=True)
class DailyLedger:
    broker_day: str
    server: str
    account_login: str
    symbol: str
    starting_equity: Decimal
    realized_net: Decimal
    trades_today: int
    processed_trade_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        try:
            date.fromisoformat(self.broker_day)
        except (TypeError, ValueError) as exc:
            raise ValueError("broker_day must be an ISO YYYY-MM-DD date") from exc
        if self.server != EXPECTED_SERVER:
            raise ValueError("ledger server does not match the approved demo server")
        if self.symbol != EXPECTED_SYMBOL:
            raise ValueError("ledger symbol must be XAUUSD")
        if not self.account_login.strip():
            raise ValueError("account_login is required to bind the ledger")
        if not self.starting_equity.is_finite() or self.starting_equity <= 0:
            raise ValueError("starting_equity must be finite and positive")
        if not self.realized_net.is_finite():
            raise ValueError("realized_net must be finite")
        if self.trades_today < 0:
            raise ValueError("trades_today cannot be negative")
        if len(set(self.processed_trade_ids)) != len(self.processed_trade_ids):
            raise ValueError("processed trade IDs must be unique")
        if any(not item.strip() for item in self.processed_trade_ids):
            raise ValueError("processed trade IDs cannot be blank")
        if self.trades_today != len(self.processed_trade_ids):
            raise ValueError("trade count must match processed trade IDs")

    def record_closed_trade(self, trade_id: str, net_result: Decimal) -> "DailyLedger":
        """Apply one fully closed trade once; duplicate IDs are ignored."""
        if not trade_id.strip():
            raise ValueError("trade_id is required")
        if not net_result.is_finite():
            raise ValueError("net_result must be finite")
        if trade_id in self.processed_trade_ids:
            return self
        return DailyLedger(
            broker_day=self.broker_day,
            server=self.server,
            account_login=self.account_login,
            symbol=self.symbol,
            starting_equity=self.starting_equity,
            realized_net=self.realized_net + net_result,
            trades_today=self.trades_today + 1,
            processed_trade_ids=self.processed_trade_ids + (trade_id,),
        )


def save_ledger(path: str | Path, ledger: DailyLedger) -> None:
    """Atomically replace a JSON ledger. Use one writer per ledger path."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "broker_day": ledger.broker_day,
        "server": ledger.server,
        "account_login": ledger.account_login,
        "symbol": ledger.symbol,
        "starting_equity": str(ledger.starting_equity),
        "realized_net": str(ledger.realized_net),
        "trades_today": ledger.trades_today,
        "processed_trade_ids": list(ledger.processed_trade_ids),
    }
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False,
        ) as handle:
            temporary_name = handle.name
            json.dump(payload, handle, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, destination)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def load_ledger(
    path: str | Path, *, expected_day: str, expected_account_login: str
) -> DailyLedger:
    """Load only a matching ledger; missing/stale/corrupt data must stop entries."""
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("daily ledger is unreadable; entries must remain disabled") from exc

    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported daily ledger schema")
    try:
        ledger = DailyLedger(
            broker_day=payload["broker_day"],
            server=payload["server"],
            account_login=payload["account_login"],
            symbol=payload["symbol"],
            starting_equity=D(payload["starting_equity"]),
            realized_net=D(payload["realized_net"]),
            trades_today=int(payload["trades_today"]),
            processed_trade_ids=tuple(payload["processed_trade_ids"]),
        )
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise ValueError("daily ledger validation failed; entries must remain disabled") from exc

    if ledger.broker_day != expected_day:
        raise ValueError("ledger day mismatch; reconcile and initialize a new broker day")
    if ledger.account_login != expected_account_login:
        raise ValueError("ledger account mismatch; entries must remain disabled")
    return ledger
