#!/usr/bin/env python3
"""Exploratory, causal-entry / forward-outcome anatomy for frozen V16 F/G/H.

Features are calculated only from quotes at or before entry. MFE/MAE and
threshold outcomes are forward labels, never input features. This is not a
strategy replay and deliberately does not model affordability or margin.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from silent_rapid.v16_data import load_v161_sessions
from silent_rapid.v16_replay import AccountConfig, CANDIDATES



def causal_features(session, index: int) -> dict:
    """Compute only entry-time or earlier features; never read bars[index:] for features."""
    bars = session.bars
    prior = bars[max(0, index - 61):index]
    closes = [float(row[3]) for row in prior]
    ranges = [float(row[1]) - float(row[2]) for row in prior]
    spreads = [
        float(row[4]) - float(row[0])
        for row in prior
    ]

    def ret(period: int):
        if len(closes) < period + 1:
            return None
        base = closes[-period - 1]
        return (closes[-1] / base - 1.0) if base else None

    def vol(period: int):
        if len(closes) < period + 1:
            return None
        changes = []
        for a, b in zip(closes[-period - 1:-1], closes[-period:]):
            if a <= 0 or b <= 0:
                return None
            changes.append((b / a) - 1.0)
        if len(changes) < 2:
            return None
        mean = sum(changes) / len(changes)
        return (sum((x - mean) ** 2 for x in changes) / len(changes)) ** 0.5

    def mean_tail(values, period):
        if len(values) < period:
            return None
        return sum(values[-period:]) / period

    previous_close = closes[-1] if closes else None
    high60 = max((float(row[1]) for row in prior[-60:]), default=None)
    low60 = min((float(row[2]) for row in prior[-60:]), default=None)
    width60 = high60 - low60 if high60 is not None and low60 is not None else None
    location60 = (
        (previous_close - low60) / width60
        if previous_close is not None and width60 and width60 > 0
        else None
    )
    changes30 = [
        (b / a) - 1.0
        for a, b in zip(closes[-31:-1], closes[-30:])
        if a > 0
    ]
    efficiency30 = (
        abs(sum(changes30)) / sum(abs(x) for x in changes30)
        if changes30 and sum(abs(x) for x in changes30) > 0
        else None
    )
    spread_median_15 = (
        sorted(spreads[-15:])[len(spreads[-15:]) // 2]
        if len(spreads) >= 15 else None
    )
    result = {
        "prior_return_5": ret(5),
        "prior_return_15": ret(15),
        "prior_return_30": ret(30),
        "prior_return_60": ret(60),
        "prior_realized_vol_15": vol(15),
        "prior_realized_vol_30": vol(30),
        "prior_realized_vol_60": vol(60),
        "prior_mean_range_5": mean_tail(ranges, 5),
        "prior_mean_range_15": mean_tail(ranges, 15),
        "prior_mean_range_30": mean_tail(ranges, 30),
        "prior_spread_median_15": spread_median_15,
        "prior_close_location_60": location60,
        "prior_trend_efficiency_30": efficiency30,
        "prior_bar_count": len(prior),
    }
    return {
        key: (round(value, 10) if value is not None else None)
        for key, value in result.items()
    }



def opportunity_rows(sessions, config: AccountConfig = AccountConfig()) -> list[dict]:
    records: list[dict] = []
    for session in sessions:
        for name, candidate in CANDIDATES.items():
            indices = session.schedules.get((candidate.window, candidate.rank), ())
            for raw_i in indices:
                i = int(raw_i)
                if i >= len(session.bars) - 1:
                    continue
                spread = float(session.spreads[i])
                if spread < -1e-9 or spread > config.max_spread + 1e-9:
                    continue
                if candidate.stop <= spread + config.entry_slippage + 1e-9:
                    records.append({
                        "date": session.date, "candidate": name,
                        "entry_time_utc": session.times[i].isoformat(),
                        "entry_index": i, "spread": spread,
                        "status": "STOP_TOO_SMALL_FOR_COSTS",
                    })
                    continue

                # All frozen V16 candidates are SELL. Entry is BID less entry slippage;
                # exits are ASK-side executable prices.
                entry = float(session.bars[i][0]) - config.entry_slippage
                prior_ranges = [
                    float(session.bars[k][1]) - float(session.bars[k][2])
                    for k in range(max(0, i - 30), i)
                ]
                prior_mean30 = sum(prior_ranges) / 30 if len(prior_ranges) == 30 else None
                prior60 = session.bars[max(0, i - 60):i]
                prior_range60 = (
                    max(float(row[1]) for row in prior60)
                    - min(float(row[2]) for row in prior60)
                    if len(prior60) == 60 else None
                )

                gross_target = candidate.target + config.round_trip_cost
                first_hit = "SESSION_CLOSE"
                exit_index = len(session.bars) - 1
                ambiguous = False
                for j in range(i, len(session.bars)):
                    row = session.bars[j]
                    opening = entry - float(row[4])
                    if opening <= -candidate.stop + 1e-9:
                        first_hit, exit_index = "SL_GAP", j
                        break
                    if opening >= gross_target - 1e-9:
                        first_hit, exit_index = "TP_GAP", j
                        break
                    stop_hit = float(row[5]) - entry >= candidate.stop - 1e-9
                    target_hit = entry - float(row[6]) >= gross_target - 1e-9
                    if stop_hit and target_hit:
                        ambiguous = True
                        first_hit, exit_index = "AMBIGUOUS_STOP_FIRST", j
                        break
                    if stop_hit:
                        first_hit, exit_index = "SL", j
                        break
                    if target_hit:
                        first_hit, exit_index = "TP", j
                        break

                # Trade-horizon excursions stop at the first modeled exit.
                # Full remaining-session excursions are kept separately as market context.
                trade_path = session.bars[i:exit_index + 1]
                session_path = session.bars[i:]
                trade_ask_highs = [float(row[5]) for row in trade_path]
                trade_ask_lows = [float(row[6]) for row in trade_path]
                session_ask_highs = [float(row[5]) for row in session_path]
                session_ask_lows = [float(row[6]) for row in session_path]
                mfe_trade = max(0.0, entry - min(trade_ask_lows))
                mae_trade = max(0.0, max(trade_ask_highs) - entry)
                mfe_session = max(0.0, entry - min(session_ask_lows))
                mae_session = max(0.0, max(session_ask_highs) - entry)
                mfe_trade_index = min(range(len(trade_ask_lows)), key=lambda k: trade_ask_lows[k])
                mae_trade_index = max(range(len(trade_ask_highs)), key=lambda k: trade_ask_highs[k])
                mfe_session_index = min(range(len(session_ask_lows)), key=lambda k: session_ask_lows[k])
                mae_session_index = max(range(len(session_ask_highs)), key=lambda k: session_ask_highs[k])

                records.append({
                    "date": session.date,
                    "candidate": name,
                    "window": candidate.window,
                    "rank": candidate.rank,
                    "entry_time_utc": session.times[i].isoformat(),
                    "entry_index": i,
                    "entry_bid_minus_slippage": round(entry, 5),
                    "spread": round(spread, 5),
                    **causal_features(session, i),
                    "prior_mean_range_30": round(prior_mean30, 5) if prior_mean30 is not None else None,
                    "prior_range_60": round(prior_range60, 5) if prior_range60 is not None else None,
                    "stop_distance": candidate.stop,
                    "net_target_parameter": candidate.target,
                    "gross_target_distance_including_modeled_cost": round(gross_target, 5),
                    "mfe_until_first_exit": round(mfe_trade, 5),
                    "mae_until_first_exit": round(mae_trade, 5),
                    "minutes_to_mfe_until_first_exit": mfe_trade_index,
                    "minutes_to_mae_until_first_exit": mae_trade_index,
                    "mfe_remaining_session": round(mfe_session, 5),
                    "mae_remaining_session": round(mae_session, 5),
                    "minutes_to_mfe_remaining_session": mfe_session_index,
                    "minutes_to_mae_remaining_session": mae_session_index,
                    "first_threshold_outcome": first_hit,
                    "minutes_to_first_outcome": exit_index - i,
                    "intrabar_ambiguous": ambiguous,
                    "status": "ANALYZED",
                    "margin_and_affordability_modeled": False,
                    "forward_labels_are_not_features": True,
                })
    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_gz", type=Path)
    parser.add_argument("--output", type=Path, default=Path("v16_opportunity_research"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    config = AccountConfig()
    sessions = load_v161_sessions(args.csv_gz, config)
    rows = opportunity_rows(sessions, config)
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with (args.output / "opportunities.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    summary = {}
    for name in CANDIDATES:
        group = [row for row in rows if row["candidate"] == name and row["status"] == "ANALYZED"]
        summary[name] = {
            "opportunities": len(group),
            "tp_first": sum(row["first_threshold_outcome"] in {"TP", "TP_GAP"} for row in group),
            "sl_first": sum(row["first_threshold_outcome"] in {"SL", "SL_GAP", "AMBIGUOUS_STOP_FIRST"} for row in group),
            "session_close": sum(row["first_threshold_outcome"] == "SESSION_CLOSE" for row in group),
            "ambiguous": sum(bool(row["intrabar_ambiguous"]) for row in group),
        }
    metadata = {
        "dataset_file": args.csv_gz.name,
        "included_sessions": len(sessions),
        "candidate_summary": summary,
        "classification": "EXPLORATORY_DEVELOPMENT_ON_EXAMINED_2024_DATA",
        "causal_feature_version": "v2_prior_m1_returns_volatility_range_spread_trend",
        "causal_features_use_only_bars_before_entry_index": True,
        "features_are_entry_time_causal": True,
        "mfe_mae_and_outcome_are_forward_labels_only": True,
        "not_a_strategy_replay": True,
        "margin_affordability_stopout_and_account_survival_not_modeled": True,
        "quote_source_caveat": "Dukascopy proxy quotes, not BTCDana-native executable quotes",
    }
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
