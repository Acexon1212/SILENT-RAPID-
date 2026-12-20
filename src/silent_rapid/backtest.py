"""Event-driven tick replay for pre-defined paper-trade instructions.

This is a research simulator, not a strategy generator and not a broker adapter.
All triggers use executable exit-side quotes; fills include adverse slippage.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from collections.abc import Iterable, Sequence

from .challenge import ChallengeStatus, DailyChallenge
from .models import Side, Tick
from .sniper_controls import Bar, generate_sniper_signal, protective_stop


@dataclass(frozen=True, slots=True)
class TradeInstruction:
    signal_time_msc: int
    side: Side
    stop_distance: float
    target_distance: float
    lots: float
    max_hold_ms: int = 30_000
    strategy: str = "external_signal"

    def validate(self) -> None:
        if self.signal_time_msc <= 0:
            raise ValueError("signal_time_msc must be positive")
        if self.stop_distance <= 0 or self.target_distance <= 0 or self.lots <= 0:
            raise ValueError("Stop, target and lots must be positive")
        if self.max_hold_ms <= 0:
            raise ValueError("max_hold_ms must be positive")


@dataclass(frozen=True, slots=True)
class PaperConfig:
    value_per_price_unit_per_lot: float
    round_trip_commission_per_lot: float
    adverse_slippage_per_side: float = 0.0
    entry_latency_ms: int = 0
    max_entry_wait_ms: int = 2_000
    day_utc_offset_minutes: int = 60
    starting_balance: float = 10.0
    target_balance: float = 50.0
    failure_balance: float = 0.0
    opening_fee_per_lot: float = 0.0
    max_entry_spread: float | None = None
    wait_for_entry_spread: bool = False
    session_start_hour_wat: int | None = None
    session_end_hour_wat: int | None = None
    max_trades_per_day: int | None = None
    break_even_trigger_account: float | None = None
    trailing_distance_price: float = 0.0
    equity_profit_lock: bool = True
    max_risk_per_trade_fraction: float | None = None
    max_daily_drawdown_fraction: float | None = None

    def validate(self) -> None:
        if self.value_per_price_unit_per_lot <= 0:
            raise ValueError("value_per_price_unit_per_lot must be positive")
        if (
            self.round_trip_commission_per_lot < 0
            or self.opening_fee_per_lot < 0
            or self.adverse_slippage_per_side < 0
        ):
            raise ValueError("Fees and slippage cannot be negative")
        if self.entry_latency_ms < 0 or self.max_entry_wait_ms < 0:
            raise ValueError("Latency and entry wait cannot be negative")
        if self.max_entry_spread is not None and self.max_entry_spread <= 0:
            raise ValueError("max_entry_spread must be positive when configured")
        if (self.session_start_hour_wat is None) != (self.session_end_hour_wat is None):
            raise ValueError("Both session start and end must be configured together")
        if self.session_start_hour_wat is not None and not (0 <= self.session_start_hour_wat < self.session_end_hour_wat <= 24):
            raise ValueError("Invalid WAT session window")
        if self.max_trades_per_day is not None and self.max_trades_per_day < 1:
            raise ValueError("max_trades_per_day must be at least one")
        if self.break_even_trigger_account is not None and self.break_even_trigger_account <= 0:
            raise ValueError("break_even_trigger_account must be positive")
        if self.trailing_distance_price < 0:
            raise ValueError("trailing_distance_price cannot be negative")
        for name, value in (("max_risk_per_trade_fraction", self.max_risk_per_trade_fraction),
                            ("max_daily_drawdown_fraction", self.max_daily_drawdown_fraction)):
            if value is not None and not 0 < value < 1:
                raise ValueError(f"{name} must be between zero and one")


@dataclass(frozen=True, slots=True)
class PaperTradeResult:
    signal_time_msc: int
    entry_time_msc: int
    exit_time_msc: int
    side: Side
    entry_fill: float
    exit_fill: float
    lots: float
    gross_pnl: float
    commission: float
    net_pnl: float
    exit_reason: str
    strategy: str
    challenge_day: str
    balance_after: float


@dataclass(frozen=True, slots=True)
class DailyResult:
    day: str
    status: str
    ending_balance: float
    trades: int


@dataclass(frozen=True, slots=True)
class BacktestResult:
    trades: tuple[PaperTradeResult, ...]
    daily: tuple[DailyResult, ...]
    skipped_signals: int
    risk_rejected_signals: int = 0


def _day_key(time_msc: int, offset_minutes: int) -> str:
    instant = datetime.fromtimestamp(time_msc / 1000, tz=timezone.utc)
    local = instant + timedelta(minutes=offset_minutes)
    return local.date().isoformat()


def _reported_status(challenge: DailyChallenge) -> str:
    # A day that ends between $0 and $50 is not a win or a failure.
    return (
        "UNRESOLVED"
        if challenge.status is ChallengeStatus.ACTIVE
        else challenge.status.value
    )


def _exit_quote(side: Side, tick: Tick) -> float:
    return tick.bid if side is Side.BUY else tick.ask


def _entry_quote(side: Side, tick: Tick) -> float:
    return tick.ask if side is Side.BUY else tick.bid


def _adverse_fill(side: Side, quote: float, slippage: float, *, entering: bool) -> float:
    if side is Side.BUY:
        return quote + slippage if entering else quote - slippage
    return quote - slippage if entering else quote + slippage


def run_backtest(
    ticks: Iterable[Tick],
    instructions: Iterable[TradeInstruction],
    config: PaperConfig,
) -> BacktestResult:
    """Replay one position at a time, resetting the challenge each WAT day.

    Signals are evaluated only after their signal timestamp. Entry occurs at
    the first later quote after configured latency. A position is closed by
    executable-side TP/SL, max holding time, WAT day end, or end of data.
    Fees are included in realized P/L at close; opening_fee_per_lot models a
    broker fee charged on entry but reconciled into the completed trade here.
    """
    config.validate()
    tick_list = list(ticks)
    signal_list = sorted(instructions, key=lambda item: item.signal_time_msc)
    for tick in tick_list:
        tick.validate()
    if any(a.time_msc > b.time_msc for a, b in zip(tick_list, tick_list[1:])):
        raise ValueError("Ticks must be chronological")
    for instruction in signal_list:
        instruction.validate()

    results: list[PaperTradeResult] = []
    daily_results: list[DailyResult] = []
    skipped = 0
    risk_rejected = 0
    signal_index = 0
    active_day: str | None = None
    challenge: DailyChallenge | None = None
    position: dict | None = None
    last_tick: Tick | None = None
    daily_locked = False
    daily_drawdown_locked = False
    entries_today = 0

    def close_position(tick: Tick, reason: str, day: str) -> None:
        nonlocal position, challenge
        assert position is not None and challenge is not None
        instruction: TradeInstruction = position["instruction"]
        exit_quote = _exit_quote(instruction.side, tick)
        exit_fill = _adverse_fill(
            instruction.side, exit_quote, config.adverse_slippage_per_side, entering=False
        )
        multiplier = config.value_per_price_unit_per_lot * instruction.lots
        direction = 1.0 if instruction.side is Side.BUY else -1.0
        gross = (exit_fill - position["entry_fill"]) * multiplier * direction
        commission = (
            config.round_trip_commission_per_lot + config.opening_fee_per_lot
        ) * instruction.lots
        net = gross - commission
        challenge.apply_net_pnl(net)
        results.append(PaperTradeResult(
            signal_time_msc=instruction.signal_time_msc,
            entry_time_msc=position["entry_time_msc"],
            exit_time_msc=tick.time_msc,
            side=instruction.side,
            entry_fill=position["entry_fill"],
            exit_fill=exit_fill,
            lots=instruction.lots,
            gross_pnl=gross,
            commission=commission,
            net_pnl=net,
            exit_reason=reason,
            strategy=instruction.strategy,
            challenge_day=day,
            balance_after=challenge.balance,
        ))
        position = None

    for tick in tick_list:
        day = _day_key(tick.time_msc, config.day_utc_offset_minutes)
        if active_day != day:
            if position is not None and last_tick is not None and active_day is not None:
                close_position(last_tick, "DAY_END", active_day)
            if challenge is not None and active_day is not None:
                daily_results.append(DailyResult(
                    active_day, ("WON_EQUITY_LOCK" if daily_locked else
                                 "DAILY_DRAWDOWN_LOCK" if daily_drawdown_locked else _reported_status(challenge)),
                    challenge.balance, challenge.trades
                ))
            active_day = day
            challenge = DailyChallenge(
                starting_balance=config.starting_balance,
                target_balance=config.target_balance,
                failure_balance=config.failure_balance,
            )
            daily_locked = False
            daily_drawdown_locked = False
            entries_today = 0

        if position is not None:
            instruction = position["instruction"]
            executable_exit = _exit_quote(instruction.side, tick)
            exit_fill_mark = _adverse_fill(
                instruction.side, executable_exit, config.adverse_slippage_per_side,
                entering=False,
            )
            multiplier = config.value_per_price_unit_per_lot * instruction.lots
            direction = 1.0 if instruction.side is Side.BUY else -1.0
            gross_mark = (exit_fill_mark - position["entry_fill"]) * multiplier * direction
            all_fees = (
                config.round_trip_commission_per_lot + config.opening_fee_per_lot
            ) * instruction.lots
            equity = challenge.balance + gross_mark - all_fees
            if config.equity_profit_lock and equity >= config.target_balance:
                close_position(tick, "DAILY_PROFIT_LOCK", active_day)
                daily_locked = True
            elif (config.max_daily_drawdown_fraction is not None
                  and equity <= config.starting_balance * (1 - config.max_daily_drawdown_fraction)):
                close_position(tick, "DAILY_DRAWDOWN_LOCK", active_day)
                daily_drawdown_locked = True
            elif config.break_even_trigger_account is not None:
                update = protective_stop(
                    side=instruction.side,
                    entry_price=position["entry_fill"],
                    current_executable_price=exit_fill_mark,
                    current_stop=position["stop_price"],
                    lots=instruction.lots,
                    value_per_price_unit_per_lot=config.value_per_price_unit_per_lot,
                    opening_fee_per_lot=(
                        config.opening_fee_per_lot + config.round_trip_commission_per_lot
                    ),
                    trigger_profit_account=config.break_even_trigger_account,
                    trailing_distance_price=config.trailing_distance_price,
                )
                position["stop_price"] = update.stop_price
            if position is not None:
                if instruction.side is Side.BUY:
                    stop_hit = executable_exit <= position["stop_price"]
                    target_hit = executable_exit >= position["target_price"]
                else:
                    stop_hit = executable_exit >= position["stop_price"]
                    target_hit = executable_exit <= position["target_price"]
                if stop_hit:
                    close_position(tick, "STOP_LOSS", active_day)
                elif target_hit:
                    close_position(tick, "TAKE_PROFIT", active_day)
                elif tick.time_msc - position["entry_time_msc"] >= instruction.max_hold_ms:
                    close_position(tick, "TIME_EXIT", active_day)
            if (position is None and config.max_daily_drawdown_fraction is not None
                    and challenge.balance <= config.starting_balance * (1 - config.max_daily_drawdown_fraction)):
                daily_drawdown_locked = True

        if (position is None and challenge is not None and challenge.status is ChallengeStatus.ACTIVE
                and not daily_locked and not daily_drawdown_locked):
            while signal_index < len(signal_list) and signal_list[signal_index].signal_time_msc < tick.time_msc:
                instruction = signal_list[signal_index]
                signal_index += 1
                if _day_key(instruction.signal_time_msc, config.day_utc_offset_minutes) != active_day:
                    skipped += 1
                    continue
                if config.session_start_hour_wat is not None:
                    local_time = datetime.fromtimestamp(
                        tick.time_msc / 1000, tz=timezone.utc
                    ) + timedelta(minutes=config.day_utc_offset_minutes)
                    minute_of_day = local_time.hour * 60 + local_time.minute
                    if not (
                        config.session_start_hour_wat * 60
                        <= minute_of_day
                        < config.session_end_hour_wat * 60
                    ):
                        skipped += 1
                        continue
                if config.max_trades_per_day is not None and entries_today >= config.max_trades_per_day:
                    skipped += 1
                    continue
                if config.max_risk_per_trade_fraction is not None:
                    estimated_stop_risk = (
                        (instruction.stop_distance + config.adverse_slippage_per_side)
                        * instruction.lots * config.value_per_price_unit_per_lot
                        + (config.opening_fee_per_lot + config.round_trip_commission_per_lot)
                        * instruction.lots
                    )
                    risk_budget = challenge.balance * config.max_risk_per_trade_fraction
                    if estimated_stop_risk > risk_budget:
                        skipped += 1
                        risk_rejected += 1
                        continue
                eligible_after = instruction.signal_time_msc + config.entry_latency_ms
                if tick.time_msc <= eligible_after:
                    signal_index -= 1
                    break
                if tick.time_msc - eligible_after > config.max_entry_wait_ms:
                    skipped += 1
                    continue
                # Optional causal entry filter: use only the executable quote at fill time.
                if config.max_entry_spread is not None and tick.spread > config.max_entry_spread:
                    if config.wait_for_entry_spread:
                        # Keep this signal at the head of the queue and retry
                        # on the next quote until the wait window expires.
                        signal_index -= 1
                        break
                    skipped += 1
                    continue
                quote = _entry_quote(instruction.side, tick)
                entry_fill = _adverse_fill(
                    instruction.side, quote, config.adverse_slippage_per_side, entering=True
                )
                if instruction.side is Side.BUY:
                    stop_price = entry_fill - instruction.stop_distance
                    target_price = entry_fill + instruction.target_distance
                else:
                    stop_price = entry_fill + instruction.stop_distance
                    target_price = entry_fill - instruction.target_distance
                entries_today += 1
                position = {
                    "instruction": instruction,
                    "entry_time_msc": tick.time_msc,
                    "entry_fill": entry_fill,
                    "stop_price": stop_price,
                    "target_price": target_price,
                }
                break

        last_tick = tick

    if position is not None and last_tick is not None and active_day is not None:
        close_position(last_tick, "END_OF_DATA", active_day)
    if challenge is not None and active_day is not None:
        daily_results.append(DailyResult(
            active_day, ("WON_EQUITY_LOCK" if daily_locked else
                        "DAILY_DRAWDOWN_LOCK" if daily_drawdown_locked else _reported_status(challenge)),
            challenge.balance, challenge.trades
        ))

    return BacktestResult(tuple(results), tuple(daily_results), skipped, risk_rejected)



def build_sniper_instructions(
    m5_closed: Sequence[Bar],
    m15_closed: Sequence[Bar],
    *,
    lots: float = 0.01,
    max_hold_ms: int = 45 * 60 * 1000,
    breakout_lookback: int = 20,
) -> tuple[TradeInstruction, ...]:
    """Convert closed M5/M15 candles into causal tick-replay instructions.

    Bar.time_msc is the candle CLOSE timestamp, not its open timestamp.
    Each M5 decision sees only M5 candles up to that close and M15 candles
    whose close timestamps are no later than that M5 close. A full 120-bar
    M15 history is required to warm up the EMA50 context.
    """
    if lots <= 0 or max_hold_ms <= 0:
        raise ValueError("lots and max_hold_ms must be positive")
    m5 = tuple(m5_closed)
    m15 = tuple(m15_closed)
    if any(a.time_msc >= b.time_msc for a, b in zip(m5, m5[1:])):
        raise ValueError("M5 bars must be strictly chronological")
    if any(a.time_msc >= b.time_msc for a, b in zip(m15, m15[1:])):
        raise ValueError("M15 bars must be strictly chronological")

    instructions: list[TradeInstruction] = []
    m15_end = 0
    for index, latest in enumerate(m5):
        while m15_end < len(m15) and m15[m15_end].time_msc <= latest.time_msc:
            m15_end += 1
        available_m15 = m15[max(0, m15_end - 120):m15_end]
        if len(available_m15) < 120:
            continue
        history_m5 = m5[max(0, index - max(20, breakout_lookback)):index + 1]
        signal = generate_sniper_signal(
            history_m5,
            available_m15,
            breakout_lookback=breakout_lookback,
        )
        if signal is None:
            continue
        stop_distance = abs(signal.entry_reference - signal.stop_price)
        target_distance = abs(signal.target_price - signal.entry_reference)
        instructions.append(TradeInstruction(
            signal_time_msc=signal.time_msc,
            side=signal.side,
            stop_distance=stop_distance,
            target_distance=target_distance,
            lots=lots,
            max_hold_ms=max_hold_ms,
            strategy="M15_TREND_M5_BREAKOUT",
        ))
    return tuple(instructions)


def run_sniper_backtest(
    ticks: Iterable[Tick],
    m5_closed: Sequence[Bar],
    m15_closed: Sequence[Bar],
    config: PaperConfig,
    *,
    lots: float = 0.01,
    max_hold_ms: int = 45 * 60 * 1000,
    breakout_lookback: int = 20,
) -> BacktestResult:
    """Generate closed-candle sniper signals and replay them with agreed controls.

    This enforces 13:00–17:00 WAT, a three-entry maximum, 1% max risk per
    trade, 2% daily equity drawdown lock, $1.25 net break-even and the $50
    daily equity profit lock. Broker minimum volume can make trades ineligible.
    """
    instructions = build_sniper_instructions(
        m5_closed,
        m15_closed,
        lots=lots,
        max_hold_ms=max_hold_ms,
        breakout_lookback=breakout_lookback,
    )
    strict_config = replace(
        config,
        day_utc_offset_minutes=60,
        starting_balance=10.0,
        target_balance=50.0,
        failure_balance=0.0,
        session_start_hour_wat=13,
        session_end_hour_wat=17,
        max_trades_per_day=3,
        break_even_trigger_account=1.25,
        equity_profit_lock=True,
        max_risk_per_trade_fraction=0.01,
        max_daily_drawdown_fraction=0.02,
    )
    return run_backtest(ticks, instructions, strict_config)


def _ema(values: Sequence[float], period: int) -> list[float]:
    """Causal EMA seeded with the first value; output aligns with input."""
    if period < 1:
        raise ValueError("EMA period must be positive")
    if not values:
        return []
    alpha = 2.0 / (period + 1)
    result = [float(values[0])]
    for value in values[1:]:
        result.append(alpha * float(value) + (1 - alpha) * result[-1])
    return result


def _atr_values(bars: Sequence[Bar], period: int = 14) -> list[float]:
    """Causal simple-average true range, aligned with bars."""
    if period < 1:
        raise ValueError("ATR period must be positive")
    ranges: list[float] = []
    previous_close: float | None = None
    for bar in bars:
        tr = bar.high - bar.low
        if previous_close is not None:
            tr = max(tr, abs(bar.high - previous_close), abs(bar.low - previous_close))
        ranges.append(tr)
        previous_close = bar.close
    result: list[float] = []
    for index in range(len(ranges)):
        window = ranges[max(0, index - period + 1):index + 1]
        result.append(sum(window) / len(window))
    return result


def build_pullback_reclaim_instructions(
    m5_closed: Sequence[Bar],
    m15_closed: Sequence[Bar],
    *,
    lots: float = 0.01,
    max_hold_ms: int = 45 * 60 * 1000,
    pullback_lookback: int = 3,
    swing_lookback: int = 5,
) -> tuple[TradeInstruction, ...]:
    """Build causal EMA pullback/reclaim instructions from closed candles.

    Both M15 and M5 must align on EMA20/EMA50. The previous one-to-three
    completed M5 candles must have touched the EMA20 area; the latest closed
    candle must cross back through EMA20 with body >= 0.2 ATR. Stop is beyond
    the preceding five-bar swing by 0.1 ATR; target is 1.5R. No future bars
    or incomplete candles are read.
    """
    if lots <= 0 or max_hold_ms <= 0:
        raise ValueError("lots and max_hold_ms must be positive")
    if pullback_lookback < 1 or swing_lookback < 2:
        raise ValueError("lookbacks must be positive (swing >= 2)")
    m5, m15 = tuple(m5_closed), tuple(m15_closed)
    if any(a.time_msc >= b.time_msc for a, b in zip(m5, m5[1:])):
        raise ValueError("M5 bars must be strictly chronological")
    if any(a.time_msc >= b.time_msc for a, b in zip(m15, m15[1:])):
        raise ValueError("M15 bars must be strictly chronological")

    m5_closes = [bar.close for bar in m5]
    m15_closes = [bar.close for bar in m15]
    m5_e20, m5_e50 = _ema(m5_closes, 20), _ema(m5_closes, 50)
    m15_e20, m15_e50 = _ema(m15_closes, 20), _ema(m15_closes, 50)
    atr = _atr_values(m5, 14)
    instructions: list[TradeInstruction] = []
    m15_end = 0
    last_signal_time = -1

    for i, bar in enumerate(m5):
        while m15_end < len(m15) and m15[m15_end].time_msc <= bar.time_msc:
            m15_end += 1
        # Require a substantial EMA50 warmup on both timeframes.
        if i < 59 or m15_end < 120 or i < swing_lookback + 1:
            continue
        j = m15_end - 1
        a = atr[i]
        if a <= 0 or bar.time_msc == last_signal_time:
            continue
        body = abs(bar.close - bar.open)
        if body < 0.2 * a:
            continue
        prior = m5[max(0, i - pullback_lookback):i]
        if len(prior) < pullback_lookback:
            continue
        # Require a genuine reclaim on this candle, not repeated continuation.
        buy_context = m15_e20[j] > m15_e50[j] and m5_e20[i] > m5_e50[i]
        sell_context = m15_e20[j] < m15_e50[j] and m5_e20[i] < m5_e50[i]
        buy_touch = any(p.low <= m5_e20[k] for k, p in
                        zip(range(i - len(prior), i), prior))
        sell_touch = any(p.high >= m5_e20[k] for k, p in
                         zip(range(i - len(prior), i), prior))
        buy_reclaim = bar.close > m5_e20[i] and m5[i - 1].close <= m5_e20[i - 1]
        sell_reclaim = bar.close < m5_e20[i] and m5[i - 1].close >= m5_e20[i - 1]
        side: Side | None = None
        if buy_context and buy_touch and buy_reclaim and bar.close > bar.open:
            side = Side.BUY
        elif sell_context and sell_touch and sell_reclaim and bar.close < bar.open:
            side = Side.SELL
        if side is None:
            continue

        swing = m5[i - swing_lookback:i]
        if side is Side.BUY:
            stop_price = min(item.low for item in swing) - 0.1 * a
            stop_distance = bar.close - stop_price
        else:
            stop_price = max(item.high for item in swing) + 0.1 * a
            stop_distance = stop_price - bar.close
        if stop_distance <= 0:
            continue
        instructions.append(TradeInstruction(
            signal_time_msc=bar.time_msc,
            side=side,
            stop_distance=stop_distance,
            target_distance=1.5 * stop_distance,
            lots=lots,
            max_hold_ms=max_hold_ms,
            strategy="M15_M5_PULLBACK_RECLAIM",
        ))
        last_signal_time = bar.time_msc
    return tuple(instructions)


def run_pullback_reclaim_backtest(
    ticks: Iterable[Tick],
    m5_closed: Sequence[Bar],
    m15_closed: Sequence[Bar],
    config: PaperConfig,
    *,
    lots: float = 0.01,
    max_hold_ms: int = 45 * 60 * 1000,
    pullback_lookback: int = 3,
    swing_lookback: int = 5,
) -> BacktestResult:
    """Replay pullback/reclaim signals under the same non-bypassable controls."""
    instructions = build_pullback_reclaim_instructions(
        m5_closed, m15_closed, lots=lots, max_hold_ms=max_hold_ms,
        pullback_lookback=pullback_lookback, swing_lookback=swing_lookback,
    )
    strict_config = replace(
        config, day_utc_offset_minutes=60, starting_balance=10.0,
        target_balance=50.0, failure_balance=0.0,
        session_start_hour_wat=13, session_end_hour_wat=17,
        max_trades_per_day=3, break_even_trigger_account=1.25,
        equity_profit_lock=True, max_risk_per_trade_fraction=0.01,
        max_daily_drawdown_fraction=0.02,
    )
    return run_backtest(ticks, instructions, strict_config)
