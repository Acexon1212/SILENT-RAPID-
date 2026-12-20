"""Causal M1 support/resistance rejection and volatility-breakout rules.

Offline instruction generation only. No live signal service or order execution.
"""
from __future__ import annotations

from collections.abc import Iterable

from .backtest import TradeInstruction
from .ema_pullback import MinuteBar, _atr, aggregate_m1_midpoint
from .models import Side, Tick


def generate_support_resistance_instructions(
    ticks: Iterable[Tick], *, lots: float = 0.01, lookback: int = 30,
    atr_period: int = 14, touch_atr: float = 0.15,
    wick_body_ratio: float = 1.2, stop_buffer_atr: float = 0.10,
    reward_risk: float = 1.5, max_hold_ms: int = 600_000,
) -> list[TradeInstruction]:
    """Trade rejection of prior-window extremes using only completed bars."""
    if lots <= 0 or min(lookback, atr_period, max_hold_ms) <= 0:
        raise ValueError("Lots, periods and hold duration must be positive")
    if min(touch_atr, wick_body_ratio, stop_buffer_atr, reward_risk) <= 0:
        raise ValueError("Strategy multipliers must be positive")
    bars = aggregate_m1_midpoint(ticks)
    atr = _atr(bars, atr_period)
    out: list[TradeInstruction] = []
    for i in range(max(lookback, atr_period), len(bars)):
        bar = bars[i]
        volatility = atr[i]
        if volatility is None or volatility <= 0:
            continue
        history = bars[i - lookback:i]
        resistance = max(x.high for x in history)
        support = min(x.low for x in history)
        span = bar.high - bar.low
        if span <= 0:
            continue
        body = abs(bar.close - bar.open)
        upper_wick = bar.high - max(bar.open, bar.close)
        lower_wick = min(bar.open, bar.close) - bar.low
        side = None
        stop = 0.0
        # Resistance rejection: probe the old high, then close back below it.
        if (bar.high >= resistance - touch_atr * volatility
                and bar.close < resistance
                and upper_wick >= max(body, volatility * 0.05) * wick_body_ratio
                and bar.close <= bar.low + 0.45 * span):
            side = Side.SELL
            stop = bar.high + stop_buffer_atr * volatility - bar.close
        # Support rejection: probe the old low, then close back above it.
        elif (bar.low <= support + touch_atr * volatility
              and bar.close > support
              and lower_wick >= max(body, volatility * 0.05) * wick_body_ratio
              and bar.close >= bar.high - 0.45 * span):
            side = Side.BUY
            stop = bar.close - (bar.low - stop_buffer_atr * volatility)
        if side is not None and stop > 0:
            out.append(TradeInstruction(
                signal_time_msc=bar.close_time_msc, side=side,
                stop_distance=stop, target_distance=stop * reward_risk,
                lots=lots, max_hold_ms=max_hold_ms,
                strategy="support_resistance_rejection_m1",
            ))
    return out


def generate_volatility_breakout_instructions(
    ticks: Iterable[Tick], *, lots: float = 0.01, lookback: int = 20,
    atr_period: int = 14, stop_atr: float = 1.0,
    target_atr: float = 1.5, min_body_atr: float = 0.35,
    max_hold_ms: int = 600_000,
) -> list[TradeInstruction]:
    """Enter only after a completed M1 candle closes beyond prior range."""
    if lots <= 0 or min(lookback, atr_period, max_hold_ms) <= 0:
        raise ValueError("Lots, periods and hold duration must be positive")
    if min(stop_atr, target_atr, min_body_atr) <= 0:
        raise ValueError("ATR multipliers must be positive")
    bars = aggregate_m1_midpoint(ticks)
    atr = _atr(bars, atr_period)
    out: list[TradeInstruction] = []
    for i in range(max(lookback, atr_period), len(bars)):
        bar = bars[i]
        volatility = atr[i]
        if volatility is None or volatility <= 0:
            continue
        prior = bars[i - lookback:i]
        upper = max(x.high for x in prior)
        lower = min(x.low for x in prior)
        body = abs(bar.close - bar.open)
        side = None
        if bar.close > upper and bar.close > bar.open and body >= min_body_atr * volatility:
            side = Side.BUY
        elif bar.close < lower and bar.close < bar.open and body >= min_body_atr * volatility:
            side = Side.SELL
        if side is not None:
            out.append(TradeInstruction(
                signal_time_msc=bar.close_time_msc, side=side,
                stop_distance=stop_atr * volatility,
                target_distance=target_atr * volatility,
                lots=lots, max_hold_ms=max_hold_ms,
                strategy="volatility_breakout_m1",
            ))
    return out
