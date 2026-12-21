#!/usr/bin/env python3
"""Run frozen V16 F/G/H against the verified V16.1 2024 quote artifact."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from silent_rapid.v16_data import load_v161_sessions
from silent_rapid.v16_replay import CANDIDATES, AccountConfig, run_frozen


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_gz", type=Path)
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--exclude-dates-json", type=Path, help="Optional calendar manifest; exclude its listed dates before replay")
    parser.add_argument("--dataset-manifest", type=Path, help="Optional merged dataset provenance manifest")
    parser.add_argument("--baseline-161", action="store_true", help="Compare results with saved original V16 161-session aggregates")
    parser.add_argument("--output", type=Path, default=Path("v16_2024_results"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    config = AccountConfig()
    sessions = load_v161_sessions(args.csv_gz, config)
    calendar_manifest = None
    if args.exclude_dates_json:
        calendar_manifest = json.loads(args.exclude_dates_json.read_text(encoding="utf-8"))
        excluded = set(calendar_manifest.get("excluded_dates", []))
        sessions = [session for session in sessions if session.date not in excluded]
        expected = calendar_manifest.get("expected_included_sessions")
        if expected is not None and len(sessions) != int(expected):
            raise ValueError(f"Calendar manifest expected {expected} sessions, found {len(sessions)}")
    summary_rows: list[dict] = []
    daily_rows: list[dict] = []
    trade_rows: list[dict] = []

    for name in ("F", "G", "H"):
        for margin_mode in ("LEVERAGE", "FIXED"):
            result = run_frozen(
                CANDIDATES[name], sessions,
                margin_mode=margin_mode, config=config, detailed=True,
            )
            daily = result.pop("daily")
            trades = result.pop("trade_log")
            summary_rows.append(result)
            daily_rows.extend({"candidate": name, "margin_mode": margin_mode, **row} for row in daily)
            trade_rows.extend({"candidate": name, "margin_mode": margin_mode, **row} for row in trades)

    original_161_baseline = {
        "F": {"final": 4.45, "trades": 3, "wins": 0, "losses": 3, "target_days": 0},
        "G": {"final": 3.88, "peak": 59.35, "trades": 44, "wins": 10, "losses": 34, "target_days": 0},
        "H": {"final": 2.30, "trades": 2, "wins": 0, "losses": 2, "target_days": 0},
    }
    baseline_comparison = None
    if args.baseline_161:
        if len(sessions) != 161:
            raise ValueError(f"Original V16 baseline comparison requires 161 sessions, got {len(sessions)}")
        checks = []
        for row in summary_rows:
            expected = original_161_baseline[row["candidate"]]
            compared = {}
            for field, expected_value in expected.items():
                actual = row[field]
                if field in {"final", "peak"}:
                    actual = round(float(actual), 2)
                else:
                    actual = int(actual)
                compared[field] = {"actual": actual, "expected": expected_value, "match": actual == expected_value}
            row["original_161_aggregate_match"] = all(item["match"] for item in compared.values())
            row["original_161_baseline_comparison"] = compared
            checks.append(row["original_161_aggregate_match"])
        baseline_comparison = {
            "source": "SILENT_RAPID.ipynb saved V16 161-session outputs",
            "all_six_aggregate_rows_match": all(checks),
            "comparison": [
                {
                    "candidate": row["candidate"],
                    "margin_mode": row["margin_mode"],
                    "match": row["original_161_aggregate_match"],
                    "fields": row["original_161_baseline_comparison"],
                }
                for row in summary_rows
            ],
            "exact_trade_level_quote_parity": False,
        }

    write_csv(args.output / "summary.csv", summary_rows)
    write_csv(args.output / "daily.csv", daily_rows)
    write_csv(args.output / "trades.csv", trade_rows)

    monthly: dict[tuple[str, str, str], dict] = {}
    for row in daily_rows:
        month = row["date"][:7]
        key = (row["candidate"], row["margin_mode"], month)
        item = monthly.setdefault(key, {
            "candidate": key[0], "margin_mode": key[1], "month": month,
            "profit": 0.0, "active_days": 0, "target_days": 0,
            "closing_balance": row["end"],
        })
        item["profit"] = round(item["profit"] + row["profit"], 2)
        item["active_days"] += int(row["traded"])
        item["target_days"] += int(row["profit"] >= config.daily_target - 1e-9)
        item["closing_balance"] = row["end"]
    write_csv(args.output / "monthly.csv", list(monthly.values()))

    metadata = {
        "dataset": args.csv_gz.name,
        "included_sessions": len(sessions),
        "calendar_manifest": calendar_manifest.get("manifest_id") if calendar_manifest else None,
        "calendar_reconstruction_only": bool(calendar_manifest),
        "dataset_manifest": json.loads(args.dataset_manifest.read_text(encoding="utf-8")) if args.dataset_manifest and args.dataset_manifest.exists() else None,
        "original_161_baseline_comparison": baseline_comparison,
        "first_date": sessions[0].date if sessions else None,
        "last_date": sessions[-1].date if sessions else None,
        "missing_weekdays_not_synthesized": True,
        "research_only": True,
        "exact_original_quote_parity": False,
        "execution": "no live orders",
        "assumptions": {
            "starting_balance": config.start,
            "daily_net_target": config.daily_target,
            "units": config.units,
            "leverage": config.leverage,
            "entry_fee": config.entry_fee,
            "exit_fee": config.exit_fee,
            "entry_slippage": config.entry_slippage,
            "exit_slippage": config.exit_slippage,
            "round_trip_cost": config.round_trip_cost,
            "max_entry_spread": config.max_spread,
            "stop_out_level": config.stop_out_level,
        },
    }
    if args.audit and args.audit.exists():
        with args.audit.open(newline="", encoding="utf-8") as handle:
            counts: dict[str, int] = defaultdict(int)
            for row in csv.DictReader(handle):
                counts[row["Status"]] += 1
        metadata["source_data_audit_status_counts"] = dict(sorted(counts.items()))
    (args.output / "metadata.json").write_text(
        json.dumps(metadata, indent=2, allow_nan=True), encoding="utf-8"
    )
    print(json.dumps({"metadata": metadata, "results": summary_rows}, indent=2, allow_nan=True))


if __name__ == "__main__":
    main()
