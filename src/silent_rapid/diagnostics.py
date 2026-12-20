"""Post-trade diagnostics for completed tick-replay fills.

These metrics explain outcomes; they must never be fed back into the same
trade's entry decision. Excursions use executable exit-side quotes.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Iterable

from .backtest import PaperTradeResult
from .models import Side, Tick


@dataclass(frozen=True, slots=True)
class TradeDiagnostic:
    strategy: str
    side: str
    entry_time_msc: int
    exit_time_msc: int
    hold_ms: int
    exit_reason: str
    net_pnl: float
    gross_pnl: float
    commission: float
    entry_spread: float
    exit_spread: float
    max_favourable_excursion_price: float
    max_adverse_excursion_price: float
    max_favourable_excursion_account: float
    max_adverse_excursion_account: float


@dataclass(frozen=True, slots=True)
class StrategyDiagnostic:
    strategy: str
    trades: int
    wins: int
    losses: int
    win_rate: float
    net_pnl: float
    expectancy: float
    profit_factor: float | None
    max_drawdown: float
    average_hold_ms: float


def diagnose_trades(
    ticks: Iterable[Tick],
    trades: Iterable[PaperTradeResult],
    *,
    value_per_price_unit_per_lot: float,
) -> tuple[TradeDiagnostic, ...]:
    """Measure post-entry MFE/MAE from executable quotes for each completed trade."""
    if value_per_price_unit_per_lot <= 0:
        raise ValueError("Contract value must be positive")
    tick_list = list(ticks)
    if any(a.time_msc > b.time_msc for a, b in zip(tick_list, tick_list[1:])):
        raise ValueError("Ticks must be chronological")
    outcomes = sorted(trades, key=lambda item: item.entry_time_msc)
    result: list[TradeDiagnostic] = []
    cursor = 0
    for trade in outcomes:
        if trade.exit_time_msc < trade.entry_time_msc:
            raise ValueError("Trade exit precedes entry")
        while cursor < len(tick_list) and tick_list[cursor].time_msc < trade.entry_time_msc:
            cursor += 1
        entry_spread = exit_spread = None
        favourable = 0.0
        adverse = 0.0
        found = False
        index = cursor
        while index < len(tick_list) and tick_list[index].time_msc <= trade.exit_time_msc:
            tick = tick_list[index]
            if tick.time_msc >= trade.entry_time_msc:
                found = True
                executable = tick.bid if trade.side is Side.BUY else tick.ask
                signed_move = (executable - trade.entry_fill) * (
                    1.0 if trade.side is Side.BUY else -1.0
                )
                favourable = max(favourable, signed_move)
                adverse = max(adverse, -signed_move)
                if entry_spread is None:
                    entry_spread = tick.spread
                exit_spread = tick.spread
            index += 1
        if not found or entry_spread is None or exit_spread is None:
            raise ValueError("No tick coverage for completed trade interval")
        multiplier = value_per_price_unit_per_lot * trade.lots
        result.append(TradeDiagnostic(
            strategy=trade.strategy,
            side=trade.side.value,
            entry_time_msc=trade.entry_time_msc,
            exit_time_msc=trade.exit_time_msc,
            hold_ms=trade.exit_time_msc - trade.entry_time_msc,
            exit_reason=trade.exit_reason,
            net_pnl=trade.net_pnl,
            gross_pnl=trade.gross_pnl,
            commission=trade.commission,
            entry_spread=entry_spread,
            exit_spread=exit_spread,
            max_favourable_excursion_price=favourable,
            max_adverse_excursion_price=adverse,
            max_favourable_excursion_account=favourable * multiplier,
            max_adverse_excursion_account=adverse * multiplier,
        ))
    return tuple(result)


def summarize_diagnostics(
    diagnostics: Iterable[TradeDiagnostic],
) -> tuple[StrategyDiagnostic, ...]:
    grouped: dict[str, list[TradeDiagnostic]] = {}
    for item in diagnostics:
        grouped.setdefault(item.strategy, []).append(item)
    summaries: list[StrategyDiagnostic] = []
    for strategy, rows in sorted(grouped.items()):
        pnls = [row.net_pnl for row in rows]
        wins = sum(value > 0 for value in pnls)
        losses = sum(value < 0 for value in pnls)
        gross_profit = sum(value for value in pnls if value > 0)
        gross_loss = -sum(value for value in pnls if value < 0)
        balance = peak = drawdown = 0.0
        for value in pnls:
            balance += value
            peak = max(peak, balance)
            drawdown = max(drawdown, peak - balance)
        summaries.append(StrategyDiagnostic(
            strategy=strategy,
            trades=len(rows),
            wins=wins,
            losses=losses,
            win_rate=wins / len(rows) if rows else 0.0,
            net_pnl=sum(pnls),
            expectancy=sum(pnls) / len(pnls) if pnls else 0.0,
            profit_factor=(gross_profit / gross_loss if gross_loss else
                           (float("inf") if gross_profit else None)),
            max_drawdown=drawdown,
            average_hold_ms=sum(row.hold_ms for row in rows) / len(rows),
        ))
    return tuple(summaries)
