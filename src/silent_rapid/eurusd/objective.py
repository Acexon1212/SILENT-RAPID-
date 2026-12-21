"""Official daily-objective scoring for the continuous EURUSD challenge."""
from dataclasses import dataclass, field
from decimal import Decimal

D = Decimal


@dataclass
class DailyObjectiveChallenge:
    starting_balance: Decimal = D("10")
    daily_target: Decimal = D("30")
    balance: Decimal = field(init=False)
    required_valid_days: int = 0
    target_days: int = 0
    missed_days: int = 0
    missing_data_days: int = 0
    status: str = "ACTIVE"
    records: list[dict] = field(default_factory=list)

    def __post_init__(self):
        if self.starting_balance <= 0 or self.daily_target <= 0:
            raise ValueError("starting balance and daily target must be positive")
        self.balance = self.starting_balance

    @property
    def achievement_rate(self) -> Decimal:
        if self.required_valid_days == 0:
            return D("0")
        return D(self.target_days) / D(self.required_valid_days)

    def record_day(self, session_date: str, net_realized_pnl: Decimal = D("0"),
                   data_complete: bool = True, traded: bool = False) -> dict:
        """Record one chronological session; missing data is not a pass or miss.

        A complete session with no trade must be recorded with traded=False
        and net_realized_pnl=0; it misses the objective. Once FAILED, status
        never returns to ACTIVE, but later sessions update the same balance.
        """
        if not session_date:
            raise ValueError("session_date is required")
        if not isinstance(net_realized_pnl, Decimal):
            net_realized_pnl = D(str(net_realized_pnl))
        if self.records and session_date <= self.records[-1]["session_date"]:
            raise ValueError("sessions must be recorded in chronological order")
        if not data_complete:
            self.missing_data_days += 1
            record = {
                "session_date": session_date, "data_status": "MISSING",
                "traded": traded, "net_realized_pnl": None,
                "target_hit": None, "challenge_status": self.status,
                "closing_balance": str(self.balance),
            }
            self.records.append(record)
            return record

        self.required_valid_days += 1
        self.balance += net_realized_pnl
        target_hit = net_realized_pnl >= self.daily_target
        if target_hit:
            self.target_days += 1
        else:
            self.missed_days += 1
            self.status = "FAILED"
        record = {
            "session_date": session_date, "data_status": "COMPLETE",
            "traded": traded, "net_realized_pnl": str(net_realized_pnl),
            "target_hit": target_hit, "challenge_status": self.status,
            "closing_balance": str(self.balance),
        }
        self.records.append(record)
        return record
