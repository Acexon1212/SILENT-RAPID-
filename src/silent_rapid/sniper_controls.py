"""Research-only hard controls and a closed-candle M5/M15 breakout candidate.

No broker API or live order execution is included. The host simulator/adapter must
act on ControlDecision.close_all; a broker can fill closes later than detection.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from collections import defaultdict
from collections.abc import Sequence

from .models import Side


class ControlAction(str, Enum):
    ALLOW = "ALLOW"
    BLOCK_ENTRIES = "BLOCK_ENTRIES"
    CLOSE_ALL_AND_LOCK = "CLOSE_ALL_AND_LOCK"


@dataclass(frozen=True, slots=True)
class ControlDecision:
    action: ControlAction
    reason: str
    day_wat: str
    observed_time_msc: int


class DailyProfitLock:
    """Latches once mark-to-market equity reaches target; resets on next WAT date."""

    def __init__(self, target_equity: float = 50.0, utc_offset_hours: int = 1) -> None:
        if target_equity <= 0:
            raise ValueError("target_equity must be positive")
        self.target_equity = target_equity
        self.utc_offset_hours = utc_offset_hours
        self._day: str | None = None
        self._locked = False
        self._trigger_time_msc: int | None = None

    @property
    def locked(self) -> bool:
        return self._locked

    @property
    def trigger_time_msc(self) -> int | None:
        return self._trigger_time_msc

    def evaluate(self, time_msc: int, equity: float) -> ControlDecision:
        if equity != equity or equity in (float("inf"), float("-inf")):
            raise ValueError("equity must be finite")
        local = datetime.fromtimestamp(time_msc / 1000, tz=timezone.utc) + timedelta(
            hours=self.utc_offset_hours
        )
        day = local.date().isoformat()
        if self._day != day:
            self._day = day
            self._locked = False
            self._trigger_time_msc = None
        if self._locked:
            return ControlDecision(
                ControlAction.BLOCK_ENTRIES, "daily_profit_lock_already_active", day, time_msc
            )
        if equity >= self.target_equity:
            self._locked = True
            self._trigger_time_msc = time_msc
            return ControlDecision(
                ControlAction.CLOSE_ALL_AND_LOCK, "equity_target_reached", day, time_msc
            )
        return ControlDecision(ControlAction.ALLOW, "equity_below_target", day, time_msc)


def in_session_wat(time_msc: int, start_hour: int = 13, end_hour: int = 17) -> bool:
    """Fixed WAT session, inclusive start and exclusive end."""
    if not (0 <= start_hour < end_hour <= 24):
        raise ValueError("Session hours must satisfy 0 <= start < end <= 24")
    local = datetime.fromtimestamp(time_msc / 1000, tz=timezone.utc) + timedelta(hours=1)
    minute = local.hour * 60 + local.minute
    return start_hour * 60 <= minute < end_hour * 60


@dataclass(frozen=True, slots=True)
class BreakEvenUpdate:
    stop_price: float
    triggered: bool
    trailing: bool


def protective_stop(
    *,
    side: Side,
    entry_price: float,
    current_executable_price: float,
    current_stop: float,
    lots: float,
    value_per_price_unit_per_lot: float,
    opening_fee_per_lot: float,
    trigger_profit_account: float = 1.25,
    trailing_distance_price: float = 0.0,
) -> BreakEvenUpdate:
    """Return a never-loosening stop after net floating profit reaches trigger.

    BUY is marked/closed on Bid; SELL on Ask. The break-even offset reserves
    the known opening fee. Unknown swap, slippage and other fees must be added
    to opening_fee_per_lot before using this as a complete net break-even.
    """
    if lots <= 0 or value_per_price_unit_per_lot <= 0:
        raise ValueError("lots and value_per_price_unit_per_lot must be positive")
    if opening_fee_per_lot < 0 or trigger_profit_account <= 0 or trailing_distance_price < 0:
        raise ValueError("Fees must be nonnegative; trigger positive; trail nonnegative")
    direction = 1.0 if side is Side.BUY else -1.0
    gross = (current_executable_price - entry_price) * direction
    multiplier = lots * value_per_price_unit_per_lot
    net_float = gross * multiplier - opening_fee_per_lot * lots
    if net_float < trigger_profit_account:
        return BreakEvenUpdate(current_stop, False, False)

    fee_offset = (opening_fee_per_lot * lots) / multiplier
    break_even = entry_price + direction * fee_offset
    if trailing_distance_price > 0:
        candidate = current_executable_price - direction * trailing_distance_price
        candidate = max(candidate, break_even) if side is Side.BUY else min(candidate, break_even)
        new_stop = max(current_stop, candidate) if side is Side.BUY else min(current_stop, candidate)
        return BreakEvenUpdate(new_stop, True, candidate != break_even)
    new_stop = max(current_stop, break_even) if side is Side.BUY else min(current_stop, break_even)
    return BreakEvenUpdate(new_stop, True, False)


class DailyTradeLimiter:
    """Limits entries per WAT day; it never forces a trade to meet a quota."""

    def __init__(self, maximum: int = 3, utc_offset_hours: int = 1) -> None:
        if maximum < 1:
            raise ValueError("maximum must be at least one")
        self.maximum = maximum
        self.utc_offset_hours = utc_offset_hours
        self._counts: dict[str, int] = defaultdict(int)

    def can_enter(self, time_msc: int) -> bool:
        day = (datetime.fromtimestamp(time_msc / 1000, tz=timezone.utc)
               + timedelta(hours=self.utc_offset_hours)).date().isoformat()
        return self._counts[day] < self.maximum

    def record_entry(self, time_msc: int) -> None:
        if not self.can_enter(time_msc):
            raise RuntimeError("daily trade limit reached")
        day = (datetime.fromtimestamp(time_msc / 1000, tz=timezone.utc)
               + timedelta(hours=self.utc_offset_hours)).date().isoformat()
        self._counts[day] += 1


@dataclass(frozen=True, slots=True)
class Bar:
    time_msc: int
    open: float
    high: float
    low: float
    close: float

    def validate(self) -> None:
        if self.time_msc <= 0 or min(self.open, self.high, self.low, self.close) <= 0:
            raise ValueError("Bar timestamp and prices must be positive")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("Invalid bar high")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("Invalid bar low")


@dataclass(frozen=True, slots=True)
class SniperSignal:
    time_msc: int
    side: Side
    entry_reference: float
    stop_price: float
    target_price: float
    atr: float
    timeframe: str = "M5"


def _ema(values: Sequence[float], period: int) -> float:
    alpha = 2.0 / (period + 1.0)
    result = values[0]
    for value in values[1:]:
        result = alpha * value + (1.0 - alpha) * result
    return result


def _atr(bars: Sequence[Bar], period: int = 14) -> float:
    ranges: list[float] = []
    for index in range(1, len(bars)):
        previous_close = bars[index - 1].close
        bar = bars[index]
        ranges.append(max(bar.high - bar.low,
                          abs(bar.high - previous_close),
                          abs(bar.low - previous_close)))
    return sum(ranges[-period:]) / min(period, len(ranges))


def generate_sniper_signal(
    m5_closed: Sequence[Bar],
    m15_closed: Sequence[Bar],
    *,
    breakout_lookback: int = 20,
    body_atr_minimum: float = 0.60,
    stop_atr: float = 1.0,
    reward_risk: float = 1.8,
) -> SniperSignal | None:
    """M15 EMA trend alignment + M5 close beyond prior range with impulse body.

    Inputs MUST contain completed candles only. The final M5 candle is compared
    with the preceding lookback candles; no intrabar or future data is used.
    """
    if breakout_lookback < 5 or body_atr_minimum <= 0 or stop_atr <= 0 or reward_risk <= 0:
        raise ValueError("Invalid sniper strategy parameters")
    if len(m5_closed) < max(15, breakout_lookback + 1) or len(m15_closed) < 50:
        return None
    for bar in (*m5_closed, *m15_closed):
        bar.validate()
    if any(a.time_msc >= b.time_msc for a, b in zip(m5_closed, m5_closed[1:])):
        raise ValueError("M5 bars must be strictly chronological")
    if any(a.time_msc >= b.time_msc for a, b in zip(m15_closed, m15_closed[1:])):
        raise ValueError("M15 bars must be strictly chronological")

    m15_closes = [bar.close for bar in m15_closed]
    fast = _ema(m15_closes[-80:], 20)
    slow = _ema(m15_closes[-120:], 50) if len(m15_closes) >= 120 else _ema(m15_closes, 50)
    latest = m5_closed[-1]
    if not in_session_wat(latest.time_msc):
        return None
    previous = m5_closed[-breakout_lookback - 1:-1]
    atr = _atr(m5_closed)
    if atr <= 0:
        return None
    body = abs(latest.close - latest.open)
    if body < body_atr_minimum * atr:
        return None

    prior_high = max(bar.high for bar in previous)
    prior_low = min(bar.low for bar in previous)
    if fast > slow and latest.close > prior_high and latest.close > latest.open:
        side = Side.BUY
        stop = latest.close - stop_atr * atr
        target = latest.close + stop_atr * atr * reward_risk
    elif fast < slow and latest.close < prior_low and latest.close < latest.open:
        side = Side.SELL
        stop = latest.close + stop_atr * atr
        target = latest.close - stop_atr * atr * reward_risk
    else:
        return None
    return SniperSignal(latest.time_msc, side, latest.close, stop, target, atr)


def entry_permission(
    time_msc: int,
    equity: float,
    profit_lock: DailyProfitLock,
    trade_limiter: DailyTradeLimiter,
) -> tuple[bool, str]:
    """Central pre-entry gate: equity lock, fixed WAT session, then daily cap."""
    lock_decision = profit_lock.evaluate(time_msc, equity)
    if lock_decision.action is not ControlAction.ALLOW:
        return False, lock_decision.reason
    if not in_session_wat(time_msc):
        return False, "outside_1300_1700_wat_session"
    if not trade_limiter.can_enter(time_msc):
        return False, "daily_trade_limit_reached"
    return True, "entry_permitted"
