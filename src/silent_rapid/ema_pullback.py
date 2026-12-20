"""Causal, closed-M1-bar EMA trend-pullback rules for historical replay only.

This module creates offline TradeInstruction objects. It is not a live signal
service and has no broker or order-execution integration.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .backtest import TradeInstruction
from .models import Side, Tick


@dataclass(frozen=True, slots=True)
class MinuteBar:
    close_time_msc: int
    open: float
    high: float
    low: float
    close: float


def aggregate_m1_midpoint(ticks: Iterable[Tick]) -> list[MinuteBar]:
    """Aggregate chronological bid/ask ticks into M1 midpoint candles."""
    bars: list[MinuteBar] = []
    current_minute: int | None = None
    values: list[float] = []
    previous_time = 0

    def finish(minute: int, prices: list[float]) -> None:
        bars.append(MinuteBar(
            close_time_msc=(minute + 1) * 60_000,
            open=prices[0], high=max(prices), low=min(prices), close=prices[-1],
        ))

    for tick in ticks:
        tick.validate()
        if tick.time_msc < previous_time:
            raise ValueError("Ticks must be chronological")
        previous_time = tick.time_msc
        minute = tick.time_msc // 60_000
        mid = tick.mid
        if current_minute is None:
            current_minute, values = minute, [mid]
        elif minute == current_minute:
            values.append(mid)
        else:
            finish(current_minute, values)
            current_minute, values = minute, [mid]
    # Do not promote the final observed minute to a closed candle: without a
    # later-minute tick, its close boundary has not been observed in the feed.
    return bars


def _ema(values: list[float], period: int) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    if len(values) < period:
        return result
    seed = sum(values[:period]) / period
    result[period - 1] = seed
    alpha = 2.0 / (period + 1)
    previous = seed
    for index in range(period, len(values)):
        previous = alpha * values[index] + (1.0 - alpha) * previous
        result[index] = previous
    return result


def _atr(bars: list[MinuteBar], period: int) -> list[float | None]:
    result: list[float | None] = [None] * len(bars)
    true_ranges: list[float] = []
    for index, bar in enumerate(bars):
        if index == 0:
            tr = bar.high - bar.low
        else:
            prior_close = bars[index - 1].close
            tr = max(bar.high - bar.low, abs(bar.high - prior_close), abs(bar.low - prior_close))
        true_ranges.append(tr)
        if index + 1 >= period:
            result[index] = sum(true_ranges[index + 1 - period:index + 1]) / period
    return result


def generate_ema_pullback_instructions(
    ticks: Iterable[Tick],
    *,
    lots: float = 0.01,
    fast_period: int = 20,
    slow_period: int = 50,
    atr_period: int = 14,
    stop_atr: float = 1.2,
    target_atr: float = 1.5,
    max_hold_ms: int = 600_000,
) -> list[TradeInstruction]:
    """Create one instruction per valid closed-bar setup, with no lookahead.

    A setup uses the previous completed candle for pullback contact and the
    current completed candle for breakout confirmation. The signal timestamp
    is the current candle close; the replay engine must wait for a later tick.
    """
    if lots <= 0 or min(fast_period, slow_period, atr_period, max_hold_ms) <= 0:
        raise ValueError("Periods, hold duration and lots must be positive")
    if fast_period >= slow_period:
        raise ValueError("fast_period must be less than slow_period")
    if stop_atr <= 0 or target_atr <= 0:
        raise ValueError("ATR multipliers must be positive")

    bars = aggregate_m1_midpoint(ticks)
    closes = [bar.close for bar in bars]
    fast = _ema(closes, fast_period)
    slow = _ema(closes, slow_period)
    atr = _atr(bars, atr_period)
    instructions: list[TradeInstruction] = []

    for index in range(1, len(bars)):
        prior = bars[index - 1]
        current = bars[index]
        if fast[index - 1] is None or slow[index - 1] is None or atr[index] is None:
            continue
        volatility = atr[index]
        side: Side | None = None
        if (
            fast[index - 1] > slow[index - 1]
            and prior.low <= fast[index - 1]
            and current.close > prior.high
            and current.close > current.open
        ):
            side = Side.BUY
        elif (
            fast[index - 1] < slow[index - 1]
            and prior.high >= fast[index - 1]
            and current.close < prior.low
            and current.close < current.open
        ):
            side = Side.SELL
        if side is None or volatility <= 0:
            continue
        instructions.append(TradeInstruction(
            signal_time_msc=current.close_time_msc,
            side=side,
            stop_distance=stop_atr * volatility,
            target_distance=target_atr * volatility,
            lots=lots,
            max_hold_ms=max_hold_ms,
            strategy="ema_trend_pullback_m1",
        ))
    return instructions
