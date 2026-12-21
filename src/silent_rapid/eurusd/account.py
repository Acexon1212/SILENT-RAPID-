"""Minimal continuous-account ledger for deterministic research tests."""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

D = Decimal


@dataclass
class Position:
    side: str
    lots: Decimal
    entry_price: Decimal
    entry_fee: Decimal
    entry_time: str
    stop_price: Optional[Decimal] = None
    target_price: Optional[Decimal] = None


@dataclass
class ContinuousAccount:
    balance: Decimal = D("10")
    daily_target: Decimal = D("30")
    daily_realized_net: Decimal = D("0")
    position: Optional[Position] = None
    trade_count: int = 0
    stopped_for_day: bool = False
    history: list[dict] = field(default_factory=list)

    def open_position(self, side: str, lots: Decimal, entry_price: Decimal,
                      entry_fee: Decimal, timestamp: str) -> None:
        if self.position is not None:
            raise ValueError("one open position maximum")
        if self.stopped_for_day or self.daily_realized_net >= self.daily_target:
            raise ValueError("daily target/lock already reached")
        if side not in {"BUY", "SELL"} or lots <= 0 or entry_price <= 0 or entry_fee < 0:
            raise ValueError("invalid position parameters")
        self.balance -= entry_fee
        self.daily_realized_net -= entry_fee
        self.position = Position(side, lots, entry_price, entry_fee, timestamp)
        self.trade_count += 1

    def close_position(self, exit_price: Decimal, gross_pnl: Decimal,
                       exit_costs: Decimal, timestamp: str) -> Decimal:
        if self.position is None:
            raise ValueError("no open position")
        if exit_price <= 0 or exit_costs < 0:
            raise ValueError("invalid exit")
        entry_fee = self.position.entry_fee
        net_after_exit_costs = gross_pnl - exit_costs
        trade_net = net_after_exit_costs - entry_fee
        self.balance += net_after_exit_costs
        self.daily_realized_net += net_after_exit_costs
        self.history.append({
            "side": self.position.side, "lots": str(self.position.lots),
            "entry_price": str(self.position.entry_price),
            "exit_price": str(exit_price), "net_pnl": str(trade_net),
            "entry_time": self.position.entry_time, "exit_time": timestamp,
        })
        self.position = None
        if self.daily_realized_net >= self.daily_target:
            self.stopped_for_day = True
        return trade_net

    def begin_next_day(self) -> None:
        """Reset daily counters only; balance is carried forward unchanged."""
        if self.position is not None:
            raise ValueError("overnight positions are disabled")
        self.daily_realized_net = D("0")
        self.trade_count = 0
        self.stopped_for_day = False
