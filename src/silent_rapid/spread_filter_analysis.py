"""Helpers for auditing spread-filter replay results."""
from __future__ import annotations


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * percentile
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    weight = index - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def build_trade_audit_rows(name, policy, threshold, trades, tick_by_time):
    """Return one row per completed trade with actual fill-time evidence."""
    rows = []
    for trade in trades:
        tick = tick_by_time.get(trade.entry_time_msc)
        delay_ms = trade.entry_time_msc - trade.signal_time_msc
        rows.append({
            "strategy": name,
            "entry_policy": policy,
            "max_entry_spread": "NONE" if threshold is None else f"{threshold:.3f}",
            "signal_time_msc": trade.signal_time_msc,
            "entry_time_msc": trade.entry_time_msc,
            "exit_time_msc": trade.exit_time_msc,
            "entry_delay_ms": delay_ms,
            "entry_spread": tick.spread if tick is not None else "",
            "side": trade.side.value,
            "entry_fill": trade.entry_fill,
            "exit_fill": trade.exit_fill,
            "exit_reason": trade.exit_reason,
            "net_pnl": trade.net_pnl,
            "challenge_day": trade.challenge_day,
        })
    return rows
