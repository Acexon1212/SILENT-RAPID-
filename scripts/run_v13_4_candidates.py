#!/usr/bin/env python3
"""Run all frozen V13.4 candidates against a recovered full-day XAUUSD dataset."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from silent_rapid.v13_4_features import build_v13_4_features
from silent_rapid.v13_4_replay import (
    ATR_MULTIPLIER_134,
    CANDIDATES_134,
    FILTER_NAMES_134,
    NOTEBOOK_BASELINE_134,
    REWARD_MULTIPLE_134,
    prepare_v13_4_sessions,
    run_all_v13_4_candidates,
)
from silent_rapid.v16_replay import AccountConfig





def json_safe(value):
    """Convert NumPy scalars and non-finite floats to strict JSON values."""
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_full_day_csv(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, compression="infer")
    timestamp_column = next(
        (column for column in ("", "Unnamed: 0", "timestamp", "Time") if column in frame.columns),
        None,
    )
    if timestamp_column is None:
        raise ValueError("Full-day dataset is missing its timestamp index column")
    timestamps = pd.to_datetime(frame.pop(timestamp_column), utc=True, errors="raise")
    frame.index = pd.DatetimeIndex(timestamps, name="Time")
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("Full-day dataset timestamps must be unique and increasing")
    return frame


def run(dataset: Path, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    raw = load_full_day_csv(dataset)
    features = build_v13_4_features(raw)
    sessions = prepare_v13_4_sessions(features)

    signal_rows = features.loc[features["SELL_REJECTION"]].copy()
    signal_rows["Date"] = signal_rows.index.date
    signal_rows["Time"] = signal_rows.index
    signal_columns = [
        "Date", "Time", "Hour", "ATR5", "ATR15",
        "WickPct", "RangeATR", "RSI5", *FILTER_NAMES_134,
    ]
    signal_rows[signal_columns].to_csv(output / "v13_4_sell_signal_features.csv", index=False)
    filter_availability = []
    total_signals = len(signal_rows)
    for filter_name in FILTER_NAMES_134:
        selected_signals = signal_rows.loc[signal_rows[filter_name]]
        filter_availability.append({
            "Filter": filter_name,
            "Signals": len(selected_signals),
            "Dates": int(pd.Series(selected_signals["Date"]).nunique()),
            "Pct": round(100 * len(selected_signals) / total_signals, 2) if total_signals else 0.0,
        })
    pd.DataFrame(filter_availability).to_csv(
        output / "filter_availability.csv", index=False
    )
    config = AccountConfig()
    summary, details = run_all_v13_4_candidates(sessions, config)

    summary.to_csv(output / "summary.csv", index=False)
    for (candidate, margin_mode), (daily, trades) in details.items():
        daily.to_csv(output / f"daily_{candidate}_{margin_mode.lower()}.csv", index=False)
        trades.to_csv(output / f"trades_{candidate}_{margin_mode.lower()}.csv", index=False)

    session_lengths = features.groupby(features.index.date).size()
    signal_counts = features.groupby(features.index.date)["SELL_REJECTION"].sum()
    candidate_signal_counts = {
        column: int(features[column].sum())
        for column in ("SELL_A", "SELL_B", "SELL_C", "SELL_D", "SELL_E", "SELL_CONTROL")
    }
    dataset_manifest_path = dataset.parent / "dataset_manifest.json"
    dataset_manifest = None
    if dataset_manifest_path.exists():
        dataset_manifest = json.loads(dataset_manifest_path.read_text(encoding="utf-8"))

    report_rows = summary.to_dict(orient="records")
    all_match = bool(report_rows) and all(bool(row["AggregateBaselineMatch"]) for row in report_rows)
    audit = {
        "run_id": "V13.4-FROZEN-245-SESSION-REPLAY",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_file": dataset.name,
        "dataset_file_sha256": sha256_file(dataset),
        "dataset_manifest": dataset_manifest,
        "raw_m1_rows": len(raw),
        "feature_decision_rows": len(features),
        "evaluated_sessions": len(sessions),
        "first_session_date": str(features.index[0].date()) if len(features) else None,
        "last_session_date": str(features.index[-1].date()) if len(features) else None,
        "decision_rows_per_session_min": int(session_lengths.min()) if len(session_lengths) else 0,
        "decision_rows_per_session_max": int(session_lengths.max()) if len(session_lengths) else 0,
        "base_rejection_signals": int(features["SELL_REJECTION"].sum()),
        "filter_availability": filter_availability,
        "base_rejection_signal_days": int((signal_counts > 0).sum()),
        "candidate_signal_counts": candidate_signal_counts,
        "candidates": CANDIDATES_134,
        "atr_stop_multiplier": ATR_MULTIPLIER_134,
        "reward_multiple": REWARD_MULTIPLE_134,
        "account_config": {
            "starting_balance": config.start,
            "daily_net_target": config.daily_target,
            "lot_size": 0.01,
            "contract_size_ounces_per_standard_lot": 100,
            "exposure_ounces": config.units,
            "leverage": config.leverage,
            "fixed_margin": config.fixed_margin,
            "entry_fee": config.entry_fee,
            "exit_fee": config.exit_fee,
            "entry_slippage": config.entry_slippage,
            "exit_slippage": config.exit_slippage,
            "round_trip_cost": config.round_trip_cost,
            "maximum_entry_spread": config.max_spread,
            "stop_out_level": config.stop_out_level,
        },
        "notebook_aggregate_baseline": NOTEBOOK_BASELINE_134,
        "aggregate_baselines_all_match": all_match,
        "parity_status": "AGGREGATE_MATCH_ONLY" if all_match else "AGGREGATE_MISMATCH",
        "exact_quote_and_date_parity": False,
        "limitations": [
            "The original Colab standalone 245-date list and per-trade quote hashes were not preserved.",
            "This replay is a source-derived reconstruction; aggregate matches do not establish exact trade-level parity.",
            "M1 OHLC execution is not tick-perfect; conservative stop-first handling is used for intrabar ambiguity.",
            "The V13.4 candidates are historically selected development baselines, not untouched out-of-sample evidence.",
        ],
        "results": report_rows,
    }
    (output / "run_manifest.json").write_text(
        json.dumps(json_safe(audit), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "sessions": len(sessions),
        "signals": int(features["SELL_REJECTION"].sum()),
        "all_aggregate_baselines_match": all_match,
        "parity_status": audit["parity_status"],
    }, indent=2))
    return audit


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/v13_4_frozen_replay"))
    args = parser.parse_args()
    run(args.dataset, args.output)


if __name__ == "__main__":
    main()
