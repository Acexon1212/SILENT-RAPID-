"""Frozen V13.4 continuous-account replay using source-derived M5/M15 features."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from silent_rapid.v16_replay import AccountConfig, EPS
from silent_rapid.profitability_diagnostics import daily_profitability_diagnostics


CANDIDATES_134 = {
    "A": ("SESSION_EMA", "ORIGINAL_THIRD", 3),
    "B": ("SESSION", "ORIGINAL_THIRD", 3),
    "C": ("WICK60", "FILTERED_THIRD", 3),
    "D": ("SESSION_RANGE", "ORIGINAL_THIRD", 3),
    "E": ("BELOW_EMA", "ORIGINAL_THIRD", 3),
    "CONTROL": ("CONTROL", "ORIGINAL_THIRD", 3),
}

NOTEBOOK_BASELINE_134 = {
    "A": {
        "FIXED": {"final": 177.76, "peak": 177.76, "trades": 17, "wins": 11, "losses": 6, "targets": 2, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
        "LEVERAGE": {"final": 177.76, "peak": 177.76, "trades": 17, "wins": 11, "losses": 6, "targets": 2, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
    },
    "B": {
        "FIXED": {"final": 174.98, "peak": 174.98, "trades": 20, "wins": 12, "losses": 8, "targets": 2, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
        "LEVERAGE": {"final": 174.98, "peak": 174.98, "trades": 20, "wins": 12, "losses": 8, "targets": 2, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
    },
    "C": {
        "FIXED": {"final": 2.09, "peak": 10.00, "trades": 2, "wins": 0, "losses": 2, "targets": 0, "failed": True, "first_date": "2026-01-15", "first_profit": -3.37},
        "LEVERAGE": {"final": 20.38, "peak": 42.52, "trades": 10, "wins": 4, "losses": 6, "targets": 0, "failed": False, "first_date": "2026-05-05", "first_profit": 5.47},
    },
    "D": {
        "FIXED": {"final": 90.10, "peak": 90.10, "trades": 11, "wins": 7, "losses": 4, "targets": 1, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
        "LEVERAGE": {"final": 90.10, "peak": 90.10, "trades": 11, "wins": 7, "losses": 4, "targets": 1, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
    },
    "E": {
        "FIXED": {"final": 59.56, "peak": 59.56, "trades": 7, "wins": 5, "losses": 2, "targets": 0, "failed": False, "first_date": "2026-01-26", "first_profit": 15.07},
        "LEVERAGE": {"final": 23.06, "peak": 23.06, "trades": 5, "wins": 3, "losses": 2, "targets": 0, "failed": False, "first_date": "2026-06-15", "first_profit": 12.49},
    },
    "CONTROL": {
        "FIXED": {"final": 100.96, "peak": 132.05, "trades": 62, "wins": 21, "losses": 41, "targets": 2, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
        "LEVERAGE": {"final": 100.96, "peak": 132.05, "trades": 62, "wins": 21, "losses": 41, "targets": 2, "failed": False, "first_date": "2026-01-09", "first_profit": 8.38},
    },
}

ATR_MULTIPLIER_134 = 1.0
REWARD_MULTIPLE_134 = 3.0
FILTER_NAMES_134 = (
    "CONTROL", "SESSION", "WICK60", "WICK65", "RANGE", "RSI", "EMA",
    "BELOW_EMA", "SESSION_WICK", "SESSION_RANGE", "SESSION_RSI",
    "SESSION_EMA", "SESSION_WICK_RSI",
)
BAR_COLUMNS_134 = (
    "BID_open", "BID_high", "BID_low", "BID_close",
    "ASK_open", "ASK_high", "ASK_low", "ASK_close",
)


def prepare_v13_4_sessions(features: pd.DataFrame):
    """Convert source-derived decision rows into the frozen V13.4 session shape."""
    missing = set(BAR_COLUMNS_134 + ("M5_ATR14", "SELL_REJECTION")) - set(features.columns)
    missing |= set(FILTER_NAMES_134) - set(features.columns)
    if missing:
        raise ValueError(f"V13.4 feature frame missing columns: {sorted(missing)}")
    if not isinstance(features.index, pd.DatetimeIndex) or features.index.tz is None:
        raise ValueError("V13.4 features require timezone-aware decision timestamps")
    if str(features.index.tz) != "UTC":
        raise ValueError("V13.4 decision timestamps must be UTC")
    if features.index.has_duplicates or not features.index.is_monotonic_increasing:
        raise ValueError("V13.4 decision timestamps must be unique and increasing")

    sessions = []
    for day, group in features.groupby(features.index.date, sort=True):
        group = group.sort_index()
        expected = pd.date_range(
            pd.Timestamp(day, tz="UTC") + pd.Timedelta(hours=1),
            periods=1140,
            freq="1min",
        )
        if not group.index.equals(expected):
            raise ValueError(f"{day}: expected continuous 01:00–19:59 UTC session rows")
        times = list(group.index)
        bars = group.loc[:, BAR_COLUMNS_134].to_numpy(dtype=float)
        atr = group["M5_ATR14"].to_numpy(dtype=float)
        candidates = []
        for i, (_, row) in enumerate(group.iterrows()):
            if bool(row["SELL_REJECTION"]):
                flags = {name: bool(row[name]) for name in FILTER_NAMES_134}
                candidates.append((i, -1, flags))
        sessions.append((day.isoformat(), times, bars, atr, candidates))
    return sessions


def _validate_v13_4_config(config: AccountConfig) -> None:
    expected = {
        "start": 10.0,
        "daily_target": 30.0,
        "units": 1.0,
        "leverage": 500.0,
        "fixed_margin": 4.57,
        "entry_fee": 0.15,
        "exit_fee": 0.15,
        "entry_slippage": 0.05,
        "exit_slippage": 0.05,
        "round_trip_cost": 0.35,
        "max_spread": 0.80,
        "stop_out_level": 0.50,
    }
    for field, value in expected.items():
        if not math.isclose(float(getattr(config, field)), value, rel_tol=0, abs_tol=EPS):
            raise ValueError(f"Frozen V13.4 account rule changed: {field} must be {value}")


def _setup_v13_4(bars, atr, i, side, margin_mode, config: AccountConfig):
    if i >= len(bars) - 1:
        return None
    bid = float(bars[i][0])
    ask = float(bars[i][4])
    spread = ask - bid
    if spread < -EPS or spread > config.max_spread + EPS:
        return None
    atr_value = float(atr[i])
    if not math.isfinite(atr_value) or atr_value <= 0:
        return None
    stop = round(atr_value * ATR_MULTIPLIER_134, 2)
    target = round(stop * REWARD_MULTIPLE_134, 2)
    if stop <= spread + config.entry_slippage + EPS:
        return None
    entry = ask + config.entry_slippage if side == 1 else bid - config.entry_slippage
    if margin_mode == "FIXED":
        margin = config.fixed_margin
    elif margin_mode == "LEVERAGE":
        margin = entry * config.units / config.leverage
    else:
        raise ValueError(f"Unknown margin mode: {margin_mode}")
    required = margin + config.entry_fee + (spread + config.entry_slippage) * config.units
    planned_loss = stop * config.units + config.round_trip_cost
    return {
        "entry": entry, "spread": spread, "stop": stop, "target": target,
        "margin": margin, "required": required, "planned_loss": planned_loss,
    }


def _execute_v13_4(bars, i, side, entry, stop, target, balance, margin, remaining, config: AccountConfig):
    stopout_distance = (
        balance - config.entry_fee - margin * config.stop_out_level
    ) / config.units
    if stopout_distance <= 0:
        raise ValueError("Non-positive stop-out distance after affordability gate")
    effective_stop = min(stop, stopout_distance)
    effective_target = min(target, (remaining + config.round_trip_cost) / config.units)
    margin_stop = stopout_distance <= stop + EPS
    ambiguous = False
    mfe = 0.0
    mae = 0.0
    minimum_floating_equity = balance - config.entry_fee

    for j in range(i, len(bars)):
        row = bars[j]
        if side == 1:
            opening = float(row[0]) - entry
            favorable = float(row[1]) - entry
            adverse = entry - float(row[2])
            closing = float(row[3]) - entry
        else:
            opening = entry - float(row[4])
            favorable = entry - float(row[6])
            adverse = float(row[5]) - entry
            closing = entry - float(row[7])

        mfe = max(mfe, favorable)
        mae = max(mae, adverse)
        minimum_floating_equity = min(
            minimum_floating_equity,
            balance - config.entry_fee - max(0.0, adverse) * config.units,
        )

        if opening <= -effective_stop + EPS:
            gross = opening
            reason = "STOP_OUT" if opening <= -stopout_distance + EPS else "SL_GAP"
            break
        if opening >= effective_target - EPS:
            gross = effective_target
            reason = "TP"
            break

        stop_hit = adverse >= effective_stop - EPS
        target_hit = favorable >= effective_target - EPS
        if stop_hit and target_hit:
            ambiguous = True
        if stop_hit:
            gross = -effective_stop
            reason = "STOP_OUT" if margin_stop else "SL"
            break
        if target_hit:
            gross = effective_target
            reason = "TP"
            break
        if j == len(bars) - 1:
            gross = closing
            reason = "SESSION_CLOSE"
            break

    profit = round(float(gross * config.units - config.round_trip_cost), 2)
    return {
        "exit_index": j,
        "profit": profit,
        "reason": reason,
        "effective_stop": effective_stop,
        "effective_target": effective_target,
        "ambiguous": ambiguous,
        "mfe": mfe,
        "mae": mae,
        "minimum_floating_equity": minimum_floating_equity,
    }


def run_v13_4(
    candidate_id: str,
    sessions,
    margin_mode: str,
    config: AccountConfig = AccountConfig(),
    selected=None,
):
    _validate_v13_4_config(config)
    if candidate_id not in CANDIDATES_134:
        raise ValueError(f"Unknown V13.4 candidate: {candidate_id}")
    filter_name, method, rank = CANDIDATES_134[candidate_id]
    selected = list(sessions if selected is None else selected)

    balance = config.start
    peak = balance
    minimum = balance
    max_closed_dd = 0.0
    max_floating_dd = 0.0
    failed = False
    failure_reason = ""
    first_failure_date = None
    target_days = 0
    target_streak = 0
    longest_target_streak = 0
    blocked_days = 0
    blocked_entries = 0
    filtered_days = 0
    insufficient_rank_days = 0
    inactive_days = 0
    no_trade_days = 0
    trades = []
    daily = []
    daily_profits = []
    stopouts = 0

    for day, times, bars, atr, candidates in selected:
        start_balance = balance
        rejected = 0
        count = 0
        traded = False
        filtered = False
        day_profit = 0.0
        day_wins = 0
        day_losses = 0

        if not candidates:
            inactive_days += 1

        for i, side, flags in candidates:
            setup = _setup_v13_4(bars, atr, i, side, margin_mode, config)
            if setup is None:
                continue
            if balance + EPS < setup["required"]:
                rejected += 1
                blocked_entries += 1
                continue

            qualifies = bool(flags[filter_name])
            if method == "ORIGINAL_THIRD":
                count += 1
                if count < rank:
                    continue
                if not qualifies:
                    filtered = True
                    break
            elif method == "FILTERED_THIRD":
                if not qualifies:
                    filtered = True
                    continue
                count += 1
                if count < rank:
                    continue
            else:
                raise ValueError(f"Unknown selection method: {method}")

            before = balance
            remaining = round(config.daily_target - round(balance - start_balance, 2), 2)
            execution = _execute_v13_4(
                bars, i, side, setup["entry"], setup["stop"], setup["target"],
                balance, setup["margin"], remaining, config,
            )
            balance = round(float(balance + execution["profit"]), 2)
            day_profit = round(balance - start_balance, 2)
            traded = True
            day_wins = int(execution["profit"] > 0)
            day_losses = int(execution["profit"] < 0)
            stopouts += int(execution["reason"] == "STOP_OUT")

            floating_peak = max(peak, before)
            max_floating_dd = max(
                max_floating_dd,
                100 * (floating_peak - execution["minimum_floating_equity"]) / floating_peak,
            )

            trades.append({
                "Date": day,
                "EntryIndex": i,
                "ExitIndex": execution["exit_index"],
                "EntryTime": times[i].isoformat(),
                "ExitTime": times[execution["exit_index"]].isoformat(),
                "Side": "BUY" if side == 1 else "SELL",
                "Lot": 0.01,
                "EntryPrice": round(setup["entry"], 5),
                "Spread": round(setup["spread"], 5),
                "ATR5": round(float(atr[i]), 5),
                "SL": setup["stop"],
                "TP": setup["target"],
                "EffectiveSL": round(execution["effective_stop"], 5),
                "EffectiveTP": round(execution["effective_target"], 5),
                "Margin": round(setup["margin"], 5),
                "RequiredBalance": round(setup["required"], 5),
                "PlannedLoss": round(setup["planned_loss"], 5),
                "BalanceBefore": before,
                "Profit": execution["profit"],
                "BalanceAfter": balance,
                "Exit": execution["reason"],
                "DurationMinutes": execution["exit_index"] - i,
                "MFE": round(execution["mfe"], 5),
                "MAE": round(execution["mae"], 5),
                "MinimumFloatingEquity": round(execution["minimum_floating_equity"], 5),
                "Ambiguous": execution["ambiguous"],
            })

            if balance <= 0:
                failed = True
                failure_reason = "ZERO_BALANCE"
                first_failure_date = day
            elif execution["reason"] == "STOP_OUT":
                failed = True
                failure_reason = "STOP_OUT"
                first_failure_date = day
            break

        if rejected:
            blocked_days += 1
        if filtered:
            filtered_days += 1
        if not traded and 0 < count < rank:
            insufficient_rank_days += 1
        if not traded:
            no_trade_days += 1

        day_profit = round(balance - start_balance, 2)
        daily_profits.append(day_profit)
        hit = day_profit >= config.daily_target - EPS
        if hit:
            target_days += 1
            target_streak += 1
            longest_target_streak = max(longest_target_streak, target_streak)
        else:
            target_streak = 0

        peak = max(peak, balance)
        minimum = min(minimum, balance)
        max_closed_dd = max(max_closed_dd, 100 * (peak - balance) / peak)

        daily.append({
            "Date": day,
            "StartBalance": start_balance,
            "DailyNetProfit": day_profit,
            "EndBalance": balance,
            "Trades": int(traded),
            "Wins": day_wins,
            "Losses": day_losses,
            "MarginRejectedEntries": rejected,
            "FilteredBeforeEntry": filtered,
            "InsufficientRank": int(not traded and 0 < count < rank),
            "TargetReached": hit,
            "MissedTarget": not hit,
            "Failed": failed,
            "SessionStatus": "PROCESSED",
        })

        if failed:
            break

    profit_values = np.array([float(row["Profit"]) for row in trades], dtype=float)
    planned_risk_pct = [
        100.0 * float(row["PlannedLoss"]) / float(row["BalanceBefore"])
        for row in trades if float(row["BalanceBefore"]) > 0
    ]
    one_pct_risk_budget = config.start * 0.01
    cost_floor_pct = 100.0 * config.round_trip_cost / config.start
    minimum_balance_for_cost_floor = config.round_trip_cost / 0.01
    max_exposure_for_cost_floor = (
        one_pct_risk_budget / config.round_trip_cost * config.units
        if config.round_trip_cost > 0 else math.inf
    )
    wins = int((profit_values > 0).sum())
    losses = int((profit_values < 0).sum())
    gross_wins = float(profit_values[profit_values > 0].sum())
    gross_losses = float(abs(profit_values[profit_values < 0].sum()))
    profit_factor = (
        gross_wins / gross_losses if gross_losses > 0
        else math.inf if gross_wins > 0 else 0.0
    )
    processed_sessions = len(daily)
    unprocessed_sessions = len(selected) - processed_sessions
    if unprocessed_sessions:
        # Once the simulated account fails, later calendar sessions are zero
        # P/L outcomes, not missing observations or silently dropped days.
        for day, _times, _bars, _atr, _candidates in selected[processed_sessions:]:
            daily_profits.append(0.0)
            daily.append({
                "Date": day,
                "StartBalance": balance,
                "DailyNetProfit": 0.0,
                "EndBalance": balance,
                "Trades": 0,
                "Wins": 0,
                "Losses": 0,
                "MarginRejectedEntries": 0,
                "FilteredBeforeEntry": False,
                "InsufficientRank": 0,
                "TargetReached": False,
                "MissedTarget": True,
                "Failed": True,
                "SessionStatus": "UNPROCESSED_AFTER_ACCOUNT_FAILURE",
            })
    missed_target_days = len(selected) - target_days

    any_future_setup = False
    any_future_affordable = False
    for _day, _times, bars, atr, candidates in selected:
        for i, side, _flags in candidates:
            setup = _setup_v13_4(bars, atr, i, side, margin_mode, config)
            if setup is not None:
                any_future_setup = True
                if balance + EPS >= setup["required"]:
                    any_future_affordable = True
                    break
        if any_future_affordable:
            break
    positive_untradeable = balance > 0 and any_future_setup and not any_future_affordable

    challenge_passed = (
        not failed
        and processed_sessions == len(selected)
        and target_days == len(selected)
    )
    if challenge_passed:
        challenge_status = "PASSED"
    elif failed:
        challenge_status = failure_reason
    else:
        challenge_status = "MISSED_DAILY_TARGET"

    daily_diagnostics = daily_profitability_diagnostics(
        daily_profits, config.daily_target, observed_sessions=processed_sessions
    )
    report = {
        "DailyProfitabilityDiagnostics": daily_diagnostics,
        "Candidate": candidate_id,
        "Filter": filter_name,
        "SelectionMethod": method,
        "Rank": rank,
        "MarginMode": margin_mode,
        "StartingBalance": config.start,
        "LotSize": 0.01,
        "ContractSizeOuncesPerStandardLot": 100,
        "ExposureOunces": 1.0,
        "DailyNetTarget": config.daily_target,
        "FinalBalance": balance,
        "NetNewProfit": round(balance - config.start, 2),
        "PeakBalance": peak,
        "MinimumClosedBalance": minimum,
        "MaximumClosedBalanceDrawdownPct": round(max_closed_dd, 4),
        "MaximumFloatingEquityDrawdownPct": round(max_floating_dd, 4),
        "Trades": len(trades),
        "Wins": wins,
        "Losses": losses,
        "WinRatePct": round(100 * wins / len(trades), 4) if trades else 0.0,
        "ProfitFactor": round(profit_factor, 5) if math.isfinite(profit_factor) else "INF",
        "AverageNetTrade": round(float(profit_values.mean()), 5) if len(profit_values) else 0.0,
        "ReferenceRiskBudgetPct": 1.0,
        "ReferenceRiskBudgetUSD": round(one_pct_risk_budget, 5),
        "ModeledRoundTripCostUSD": round(config.round_trip_cost, 5),
        "CostFloorPctOfStartingBalance": round(cost_floor_pct, 4),
        "MinimumStartingBalanceFor1PctCostFloorUSD": round(minimum_balance_for_cost_floor, 5),
        "MaximumExposureOuncesFor1PctCostFloor": round(max_exposure_for_cost_floor, 5) if math.isfinite(max_exposure_for_cost_floor) else "INF",
        "CostFloorExceeds1PctRiskBudget": config.round_trip_cost > one_pct_risk_budget + EPS,
        "MedianPlannedRiskPctOfBalance": round(float(np.median(planned_risk_pct)), 4) if planned_risk_pct else 0.0,
        "MaximumPlannedRiskPctOfBalance": round(float(max(planned_risk_pct)), 4) if planned_risk_pct else 0.0,
        "TradesExceeding1PctPlannedRisk": sum(value > 1.0 + EPS for value in planned_risk_pct),
        "TradesWithin1PctPlannedRisk": sum(value <= 1.0 + EPS for value in planned_risk_pct),
        "OnePctRiskCompliance": "FAIL" if any(value > 1.0 + EPS for value in planned_risk_pct) or cost_floor_pct > 1.0 + EPS else "PASS",
        "DailyTargetAchievements": target_days,
        "MissedTargetDays": missed_target_days,
        "LongestSuccessfulTargetStreak": longest_target_streak,
        "ActiveDays": len(trades),
        "InactiveSignalDays": inactive_days,
        "NoTradeDays": no_trade_days,
        "MarginBlockedDays": blocked_days,
        "MarginRejectedEntries": blocked_entries,
        "FilteredDays": filtered_days,
        "InsufficientRankDays": insufficient_rank_days,
        "StopOuts": stopouts,
        "PositiveButUntradeable": positive_untradeable,
        "Failed": failed,
        "FailureReason": failure_reason,
        "FailureDate": first_failure_date,
        "ChallengeStatus": challenge_status,
        "ChallengePassed": challenge_passed,
        "FirstTradeDate": trades[0]["Date"] if trades else None,
        "FirstTradeNetProfit": trades[0]["Profit"] if trades else None,
        "BestDayNetProfit": max(daily_profits) if daily_profits else 0.0,
        "WorstDayNetProfit": min(daily_profits) if daily_profits else 0.0,
        "ProcessedSessions": processed_sessions,
        "UnprocessedSessions": len(selected) - processed_sessions,
        "OriginalNotebookAggregateBaseline": NOTEBOOK_BASELINE_134[candidate_id][margin_mode],
        "AggregateBaselineMatch": None,
        "ParityScope": "Aggregate-only comparison. Original Colab per-trade files, exact date list and quote hashes were not preserved.",
        "Classification": "HISTORICALLY_SELECTED_CANDIDATE_RECONSTRUCTION",
    }
    expected = NOTEBOOK_BASELINE_134[candidate_id][margin_mode]
    report["AggregateBaselineMatch"] = (
        round(balance, 2) == expected["final"]
        and round(peak, 2) == expected["peak"]
        and len(trades) == expected["trades"]
        and wins == expected["wins"]
        and losses == expected["losses"]
        and target_days == expected["targets"]
        and failed == expected["failed"]
        and (trades[0]["Date"] if trades else None) == expected["first_date"]
        and (round(trades[0]["Profit"], 2) if trades else None) == expected["first_profit"]
    )
    return report, pd.DataFrame(daily), pd.DataFrame(trades)


def run_all_v13_4_candidates(sessions, config: AccountConfig = AccountConfig()):
    reports = []
    details = {}
    for candidate_id in CANDIDATES_134:
        for margin_mode in ("FIXED", "LEVERAGE"):
            report, daily, trades = run_v13_4(candidate_id, sessions, margin_mode, config)
            reports.append(report)
            details[(candidate_id, margin_mode)] = (daily, trades)
    return pd.DataFrame(reports), details
