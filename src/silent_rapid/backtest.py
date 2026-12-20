"""Event-driven tick replay for pre-defined paper-trade instructions.

This is a research simulator, not a strategy generator and not a broker adapter.
All triggers use executable exit-side quotes; fills include adverse slippage.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from collections.abc import Iterable

from .challenge import ChallengeStatus, DailyChallenge
from .models import Side, Tick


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
    signal_index = 0
    active_day: str | None = None
    challenge: DailyChallenge | None = None
    position: dict | None = None
    last_tick: Tick | None = None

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
                    active_day, _reported_status(challenge),
                    challenge.balance, challenge.trades
                ))
            active_day = day
            challenge = DailyChallenge(
                starting_balance=config.starting_balance,
                target_balance=config.target_balance,
                failure_balance=config.failure_balance,
            )

        if position is not None:
            instruction = position["instruction"]
            executable_exit = _exit_quote(instruction.side, tick)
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

        if position is None and challenge is not None and challenge.status is ChallengeStatus.ACTIVE:
            while signal_index < len(signal_list) and signal_list[signal_index].signal_time_msc < tick.time_msc:
                instruction = signal_list[signal_index]
                signal_index += 1
                if _day_key(instruction.signal_time_msc, config.day_utc_offset_minutes) != active_day:
                    skipped += 1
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
            active_day, _reported_status(challenge), challenge.balance, challenge.trades
        ))

    return BacktestResult(tuple(results), tuple(daily_results), skipped)
