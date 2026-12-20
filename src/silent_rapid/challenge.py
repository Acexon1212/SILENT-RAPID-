"""Daily $10-to-$50 paper challenge state; no trading or sizing decisions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math


class ChallengeStatus(str, Enum):
    ACTIVE = "ACTIVE"
    WON = "WON"
    FAILED = "FAILED"


@dataclass(slots=True)
class DailyChallenge:
    """One isolated trading-day challenge.

    Create a fresh instance for each daily challenge. Profits/losses compound
    intraday. The challenge stops only at the requested $50 target or $0.
    """

    starting_balance: float = 10.0
    target_balance: float = 50.0
    failure_balance: float = 0.0
    balance: float = 0.0
    trades: int = 0
    status: ChallengeStatus = ChallengeStatus.ACTIVE

    def __post_init__(self) -> None:
        if self.balance == 0.0:
            self.balance = self.starting_balance
        if self.starting_balance <= self.failure_balance:
            raise ValueError("Starting balance must be above failure balance")
        if self.target_balance <= self.starting_balance:
            raise ValueError("Target balance must exceed starting balance")
        if self.failure_balance < 0:
            raise ValueError("Failure balance cannot be negative")
        self._refresh_status()

    def apply_net_pnl(self, net_pnl_account: float) -> ChallengeStatus:
        """Apply a completed trade's P/L after all costs."""
        if not math.isfinite(net_pnl_account):
            raise ValueError("Trade P/L must be finite")
        if self.status is not ChallengeStatus.ACTIVE:
            raise RuntimeError("Daily challenge is already terminal")
        self.balance = max(0.0, self.balance + net_pnl_account)
        self.trades += 1
        self._refresh_status()
        return self.status

    def _refresh_status(self) -> None:
        if self.balance <= self.failure_balance:
            self.status = ChallengeStatus.FAILED
        elif self.balance >= self.target_balance:
            self.status = ChallengeStatus.WON
        else:
            self.status = ChallengeStatus.ACTIVE
