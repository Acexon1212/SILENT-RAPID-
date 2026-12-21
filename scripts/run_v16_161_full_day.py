#!/usr/bin/env python3
"""Replay the original V16 161-date calendar with full 24-hour quote bars."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from silent_rapid.v16_data import load_v16_full_day_sessions
from silent_rapid.v16_replay import AccountConfig, CANDIDATES, run_frozen


NOTEBOOK_BASELINE = {
    "F": {"final": 4.45, "trades": 3, "wins": 0, "losses": 3},
    "G": {"final": 3.88, "trades": 44, "wins": 10, "losses": 34},
    "H": {"final": 2.30, "trades": 2, "wins": 0, "losses": 2},
}



def enrich_trade_rows(rows: list[dict], sessions, candidate, config: AccountConfig) -> list[dict]:
    by_date = {session.date: session for session in sessions}
    enriched = []
    for original in rows:
        row = dict(original)
        session = by_date[row["date"]]
        i, j = int(row["entry_index"]), int(row["exit_index"])
        entry = float(session.buy_entries[i] if candidate.side == 1 else session.sell_entries[i])
        margin = float(row["required"]) - config.entry_fee - float(row["spread"]) - config.entry_slippage
        stopout_distance = (
            float(row["before"]) - config.entry_fee - margin * config.stop_out_level
        ) / config.units
        effective_stop = min(candidate.stop, stopout_distance)
        effective_target = (float(row["net_target"]) + config.round_trip_cost) / config.units
        exit_bar = session.bars[j]
        if candidate.side == -1:
            adverse_open = entry - float(exit_bar[4])
            if row["exit_reason"] == "SL_GAP" or (
                row["exit_reason"] == "STOP_OUT"
                and adverse_open <= -stopout_distance + 1e-9
            ):
                exit_price = float(exit_bar[4])
            elif row["exit_reason"] == "TP":
                exit_price = entry - effective_target
            elif row["exit_reason"] in {"SL", "STOP_OUT"}:
                exit_price = entry + effective_stop
            else:
                exit_price = float(exit_bar[7])
        else:
            adverse_open = float(exit_bar[0]) - entry
            if row["exit_reason"] == "SL_GAP" or (
                row["exit_reason"] == "STOP_OUT"
                and adverse_open <= -stopout_distance + 1e-9
            ):
                exit_price = float(exit_bar[0])
            elif row["exit_reason"] == "TP":
                exit_price = entry + effective_target
            elif row["exit_reason"] in {"SL", "STOP_OUT"}:
                exit_price = entry - effective_stop
            else:
                exit_price = float(exit_bar[3])
        row["entry_time_utc"] = session.times[i].isoformat()
        row["exit_time_utc"] = session.times[j].isoformat()
        row["entry_price"] = round(entry, 5)
        row["modeled_exit_price"] = round(exit_price, 5)
        row["effective_stop_distance"] = round(effective_stop, 5)
        row["effective_target_distance"] = round(effective_target, 5)
        enriched.append(row)
    return enriched


def replay(csv_gz: Path, output: Path) -> dict:
    config = AccountConfig()
    sessions = load_v16_full_day_sessions(csv_gz, config)
    if len(sessions) != 161:
        raise ValueError(f"Expected 161 original-calendar sessions, got {len(sessions)}")
    output.mkdir(parents=True, exist_ok=True)

    summary = []
    for name, candidate in CANDIDATES.items():
        expected = NOTEBOOK_BASELINE[name]
        for margin_mode in ("LEVERAGE", "FIXED"):
            result = run_frozen(candidate, sessions, margin_mode, config, detailed=True)
            matches = (
                round(result["final"], 2) == expected["final"]
                and result["trades"] == expected["trades"]
                and result["wins"] == expected["wins"]
                and result["losses"] == expected["losses"]
            )
            summary.append({
                "candidate": name,
                "margin_mode": margin_mode,
                "final_balance": round(result["final"], 2),
                "net_profit": round(result["net"], 2),
                "peak_balance": round(result["peak"], 2),
                "minimum_balance": round(result["minimum"], 2),
                "trades": result["trades"],
                "wins": result["wins"],
                "losses": result["losses"],
                "target_days": result["target_days"],
                "blocked_days": result["blocked_days"],
                "failed": result["failed"],
                "notebook_aggregate_baseline": expected,
                "aggregate_match": matches,
            })
            for label, key in (("daily", "daily"), ("trades", "trade_log")):
                rows = result[key]
                if label == "trades":
                    rows = enrich_trade_rows(rows, sessions, candidate, config)
                if rows:
                    with (output / f"{name}_{margin_mode}_{label}.csv").open(
                        "w", newline="", encoding="utf-8"
                    ) as handle:
                        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                        writer.writeheader()
                        writer.writerows(rows)

    parity = {
        "dataset_file": csv_gz.name,
        "included_sessions": len(sessions),
        "full_day_rows_per_session": 1440,
        "execution_bars_include_post_2000_utc": True,
        "entry_window_utc": "01:00–19:59",
        "notebook_baseline": NOTEBOOK_BASELINE,
        "summary": summary,
        "all_six_aggregate_results_match": all(row["aggregate_match"] for row in summary),
        "parity_scope": "Aggregate-only comparison. Original Colab quote hashes and per-trade CSV artifact were not preserved; exact quote/trade parity cannot be claimed.",
        "classification": "RECONSTRUCTED_FULL_DAY_REFERENCE_REPLAY",
    }
    (output / "parity.json").write_text(json.dumps(parity, indent=2) + "\n", encoding="utf-8")
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(json.dumps({
        "sessions": len(sessions),
        "all_six_aggregate_results_match": parity["all_six_aggregate_results_match"],
        "summary": summary,
    }, indent=2))
    return parity


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("full_day_csv_gz", type=Path)
    parser.add_argument("--output", type=Path, default=Path("v16_161_full_day_replay"))
    args = parser.parse_args()
    replay(args.full_day_csv_gz, args.output)


if __name__ == "__main__":
    main()
