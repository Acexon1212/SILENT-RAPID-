"""Exploratory, causal entry-spread sensitivity replay across offline strategies.

Every threshold reruns the full chronological tick replay. It is not an
out-of-sample proof and must not be used to select a live trading setting.
The trade audit records each selected signal, actual entry delay and fill-time
spread so queue effects can be inspected rather than inferred from totals.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from silent_rapid.backtest import PaperConfig, run_backtest
from silent_rapid.replay import read_instructions, read_ticks


def _profit_factor(trades):
    profit = sum(t.net_pnl for t in trades if t.net_pnl > 0)
    loss = -sum(t.net_pnl for t in trades if t.net_pnl < 0)
    return profit / loss if loss else (float("inf") if profit else 0.0)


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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticks_csv")
    parser.add_argument(
        "--strategy", action="append", required=True, metavar="NAME=SIGNALS.csv",
        help="Offline strategy instruction CSV; repeat for each strategy",
    )
    parser.add_argument(
        "--thresholds", default="0.45,0.50,0.55,0.60",
        help="Comma-separated maximum fill-time spreads; baseline is always included",
    )
    parser.add_argument("--value-per-price-unit-per-lot", type=float, required=True)
    parser.add_argument("--opening-fee-per-lot", type=float, default=0.0)
    parser.add_argument("--slippage-per-side", type=float, default=0.0)
    parser.add_argument("--latency-ms", type=int, default=0)
    parser.add_argument("--max-entry-wait-ms", type=int, default=2000)
    parser.add_argument("--output", default="spread_filter_experiment.csv")
    parser.add_argument(
        "--trade-audit-output", default=None,
        help="Optional per-trade audit CSV; defaults beside --output",
    )
    args = parser.parse_args()

    thresholds = [float(v) for v in args.thresholds.split(",") if v.strip()]
    if any(v <= 0 for v in thresholds):
        parser.error("all spread thresholds must be positive")
    strategies = []
    for item in args.strategy:
        if "=" not in item:
            parser.error("--strategy must be NAME=SIGNALS.csv")
        name, path = item.split("=", 1)
        if not name or not path:
            parser.error("--strategy must be NAME=SIGNALS.csv")
        strategies.append((name, path))

    ticks = list(read_ticks(args.ticks_csv))
    tick_by_time = {tick.time_msc: tick for tick in ticks}
    rows = []
    audit_rows = []
    for name, path in strategies:
        instructions = list(read_instructions(path))
        for threshold in [None, *thresholds]:
            policies = [("first_quote_skip", False)] if threshold is None else [
                ("first_quote_skip", False), ("wait_for_spread", True)
            ]
            for policy_name, wait_for_spread in policies:
                result = run_backtest(
                    ticks,
                    instructions,
                    PaperConfig(
                        value_per_price_unit_per_lot=args.value_per_price_unit_per_lot,
                        round_trip_commission_per_lot=0.0,
                        opening_fee_per_lot=args.opening_fee_per_lot,
                        adverse_slippage_per_side=args.slippage_per_side,
                        entry_latency_ms=args.latency_ms,
                        max_entry_wait_ms=args.max_entry_wait_ms,
                        max_entry_spread=threshold,
                        wait_for_entry_spread=wait_for_spread,
                    ),
                )
                trades = result.trades
                delays = [t.entry_time_msc - t.signal_time_msc for t in trades]
                entry_spreads = [
                    tick_by_time[t.entry_time_msc].spread
                    for t in trades if t.entry_time_msc in tick_by_time
                ]
                rows.append({
                    "strategy": name,
                    "entry_policy": policy_name,
                    "max_entry_spread": "NONE" if threshold is None else f"{threshold:.3f}",
                    "trades": len(trades),
                    "skipped_signals": result.skipped_signals,
                    "wins": sum(t.net_pnl > 0 for t in trades),
                    "losses": sum(t.net_pnl < 0 for t in trades),
                    "win_rate": (sum(t.net_pnl > 0 for t in trades) / len(trades)) if trades else 0.0,
                    "net_pnl": sum(t.net_pnl for t in trades),
                    "expectancy": (sum(t.net_pnl for t in trades) / len(trades)) if trades else 0.0,
                    "profit_factor": _profit_factor(trades),
                    "avg_entry_delay_ms": (sum(delays) / len(delays)) if delays else None,
                    "p95_entry_delay_ms": _percentile(delays, 0.95),
                    "avg_entry_spread": (sum(entry_spreads) / len(entry_spreads)) if entry_spreads else None,
                    "p95_entry_spread": _percentile(entry_spreads, 0.95),
                    "days_won": sum(d.status == "WON" for d in result.daily),
                    "days_failed": sum(d.status == "FAILED" for d in result.daily),
                    "days_unresolved": sum(d.status == "UNRESOLVED" for d in result.daily),
                })
                audit_rows.extend(build_trade_audit_rows(
                    name, policy_name, threshold, trades, tick_by_time
                ))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else []
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    audit_output = Path(args.trade_audit_output) if args.trade_audit_output else (
        output.parent / "spread_filter_trade_audit.csv"
    )
    audit_fields = [
        "strategy", "entry_policy", "max_entry_spread", "signal_time_msc",
        "entry_time_msc", "exit_time_msc", "entry_delay_ms", "entry_spread",
        "side", "entry_fill", "exit_fill", "exit_reason", "net_pnl", "challenge_day",
    ]
    with audit_output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=audit_fields)
        writer.writeheader()
        writer.writerows(audit_rows)

    print(f"Spread-filter experiment written: {output}")
    print(f"Per-trade entry audit written: {audit_output}")
    print("Exploratory only: thresholds were evaluated on this same historical sample.")
    for row in rows:
        pf = row["profit_factor"]
        print(
            f'{row["strategy"]:20s} policy={row["entry_policy"]:16s} '
            f'spread={row["max_entry_spread"]:>5s} '
            f'n={row["trades"]:3d} win={row["win_rate"]:.1%} '
            f'net={row["net_pnl"]:.2f} PF={pf:.3f} '
            f'delay={row["avg_entry_delay_ms"]}ms '
            f'entry_spread={row["avg_entry_spread"]} '
            f'W/F/U={row["days_won"]}/{row["days_failed"]}/{row["days_unresolved"]}'
        )


if __name__ == "__main__":
    main()
