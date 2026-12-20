"""Standalone reproduction of frozen V16 F/G/H account semantics."""
from __future__ import annotations
from dataclasses import dataclass
from math import isfinite
from typing import Iterable, Mapping, Sequence

EPS = 1e-9

@dataclass(frozen=True, slots=True)
class FrozenCandidate:
    name: str
    window: str
    side: int
    rank: int
    stop: float
    target: float
    loss_policy: str

CANDIDATES: Mapping[str, FrozenCandidate] = {
    "F": FrozenCandidate("F", "H15", -1, 2, 1.5, 30.0, "CONTINUE"),
    "G": FrozenCandidate("G", "H02", -1, 4, 3.5, 15.0, "ONE_LOSS"),
    "H": FrozenCandidate("H", "ALL", -1, 4, 3.5, 30.0, "ONE_LOSS"),
}

@dataclass(frozen=True, slots=True)
class AccountConfig:
    start: float = 10.0
    daily_target: float = 30.0
    leverage: float = 500.0
    fixed_margin: float = 4.57
    entry_fee: float = 0.15
    exit_fee: float = 0.15
    entry_slippage: float = 0.05
    exit_slippage: float = 0.05
    stop_out_level: float = 0.50
    max_spread: float = 0.80
    units: float = 1.0

    @property
    def round_trip_cost(self) -> float:
        return self.entry_fee + self.exit_fee + self.exit_slippage * self.units

@dataclass(frozen=True, slots=True)
class Session:
    date: str
    bars: Sequence[Sequence[float]]
    times: Sequence[object]
    spreads: Sequence[float]
    buy_entries: Sequence[float]
    sell_entries: Sequence[float]
    schedules: Mapping[tuple[str, int], Sequence[int]]

@dataclass(frozen=True, slots=True)
class Trade:
    date: str
    entry_index: int
    exit_index: int
    side: str
    before: float
    required: float
    spread: float
    stop: float
    net_target: float
    profit: float
    after: float
    exit_reason: str
    ambiguous: bool

def build_ranked_schedules(times, bid_high, bid_low, eligible_indices):
    """Rebuild V16 prior-range validity and one-entry-per-15m-block ranks."""
    n = len(times)
    if len(bid_high) != n or len(bid_low) != n:
        raise ValueError("times and price arrays must have equal lengths")
    ranges = [float(h) - float(l) for h, l in zip(bid_high, bid_low)]
    valid = [False] * n
    for i in range(60, n):
        mean30 = sum(ranges[i - 30:i]) / 30.0
        prior_high = max(float(x) for x in bid_high[i - 60:i])
        prior_low = min(float(x) for x in bid_low[i - 60:i])
        valid[i] = mean30 > 0 and prior_high - prior_low > 0
    groups = {hour: [] for hour in range(2, 20)}
    used_blocks = set()
    for raw_index in eligible_indices:
        i = int(raw_index)
        if i < 61 or i >= n or not valid[i]:
            continue
        hour = int(times[i].hour)
        if hour not in groups:
            continue
        block = (hour * 60 + int(times[i].minute)) // 15
        if block in used_blocks:
            continue
        used_blocks.add(block)
        groups[hour].append(i)
    windows = {
        "H02": [2], "H15": [15], "H02_H15": [2, 15],
        "ALL": list(range(2, 20)),
    }
    schedules = {}
    for window, hours in windows.items():
        for rank in (1, 2, 3, 4):
            chosen = [groups[h][rank - 1] for h in hours if len(groups[h]) >= rank]
            schedules[(window, rank)] = sorted(chosen)
    return schedules

def _execute(bars, index, side, entry, stop, target, balance, margin, remaining, cfg):
    stopout_distance = (balance - cfg.entry_fee - margin * cfg.stop_out_level) / cfg.units
    if stopout_distance <= 0:
        raise ValueError("Account has no positive stop-out distance")
    effective_stop = min(stop, stopout_distance)
    effective_target = min(target, (remaining + cfg.round_trip_cost) / cfg.units)
    margin_stop = stopout_distance <= stop + EPS
    ambiguous = False
    gross, reason, exit_index = 0.0, "SESSION_CLOSE", index
    for j in range(index, len(bars)):
        row = bars[j]
        if len(row) != 8:
            raise ValueError("Each quote bar must contain BID then ASK OHLC")
        if side == 1:
            opening, favorable = float(row[0]) - entry, float(row[1]) - entry
            adverse, closing = entry - float(row[2]), float(row[3]) - entry
        else:
            opening, favorable = entry - float(row[4]), entry - float(row[6])
            adverse, closing = float(row[5]) - entry, entry - float(row[7])
        if opening <= -effective_stop + EPS:
            gross = opening
            reason = "STOP_OUT" if opening <= -stopout_distance + EPS else "SL_GAP"
            exit_index = j
            break
        if opening >= effective_target - EPS:
            gross, reason, exit_index = effective_target, "TP", j
            break
        stop_hit = adverse >= effective_stop - EPS
        target_hit = favorable >= effective_target - EPS
        ambiguous = ambiguous or (stop_hit and target_hit)
        if stop_hit:
            gross = -effective_stop
            reason = "STOP_OUT" if margin_stop else "SL"
            exit_index = j
            break
        if target_hit:
            gross, reason, exit_index = effective_target, "TP", j
            break
        if j == len(bars) - 1:
            gross, reason, exit_index = closing, "SESSION_CLOSE", j
    pnl = round(gross * cfg.units - cfg.round_trip_cost, 2)
    return exit_index, pnl, reason, effective_stop, effective_target, ambiguous

def run_frozen(candidate, sessions, margin_mode="LEVERAGE", config=AccountConfig(), detailed=False):
    """Run a continuous-equity account. Do not insert missing dates as zero-trade sessions."""
    if margin_mode not in {"LEVERAGE", "FIXED"}:
        raise ValueError("margin_mode must be LEVERAGE or FIXED")
    balance = peak = minimum = config.start
    failed, failure_reason = False, ""
    trades, daily = [], []
    wins = losses = active_days = blocked_days = target_days = 0
    gross_wins = gross_losses = max_dd = 0.0
    streak = longest_streak = 0
    first_date = first_profit = None
    for session in sessions:
        if failed:
            break
        day_start, next_index = balance, 0
        traded = rejected = False
        for raw_i in session.schedules.get((candidate.window, candidate.rank), ()):
            i = int(raw_i)
            if i < next_index:
                continue
            day_profit = round(balance - day_start, 2)
            remaining = round(config.daily_target - day_profit, 2)
            if remaining <= EPS:
                break
            if i < 0 or i >= len(session.bars) - 1:
                continue
            spread = float(session.spreads[i])
            if spread < -EPS or spread > config.max_spread + EPS:
                continue
            if candidate.stop <= spread + config.entry_slippage + EPS:
                continue
            entry = float(session.buy_entries[i] if candidate.side == 1 else session.sell_entries[i])
            margin = config.fixed_margin if margin_mode == "FIXED" else entry / config.leverage
            required = margin + config.entry_fee + spread + config.entry_slippage
            if balance + EPS < required:
                rejected = True
                continue
            goal, before = min(candidate.target, remaining), balance
            j, pnl, reason, _, _, ambiguous = _execute(
                session.bars, i, candidate.side, entry, candidate.stop,
                goal + config.round_trip_cost, balance, margin, remaining, config,
            )
            balance = round(balance + pnl, 2)
            next_index, traded = j + 1, True
            trades.append(Trade(session.date, i, j, "BUY" if candidate.side == 1 else "SELL",
                                before, required, spread, candidate.stop, goal, pnl,
                                balance, reason, ambiguous))
            if first_date is None:
                first_date, first_profit = session.date, pnl
            if pnl > 0:
                wins += 1
                gross_wins += pnl
            elif pnl < 0:
                losses += 1
                gross_losses += abs(pnl)
            peak, minimum = max(peak, balance), min(minimum, balance)
            max_dd = max(max_dd, 100.0 * (peak - balance) / peak)
            if balance <= 0 or reason == "STOP_OUT":
                failed = True
                failure_reason = "ZERO_BALANCE" if balance <= 0 else "STOP_OUT"
                break
            if candidate.loss_policy == "ONE_LOSS" and pnl < 0:
                break
            if balance - day_start >= config.daily_target - EPS:
                break
        net = round(balance - day_start, 2)
        active_days += int(traded)
        blocked_days += int(rejected and not traded)
        if net >= config.daily_target - EPS:
            target_days += 1
            streak += 1
            longest_streak = max(longest_streak, streak)
        else:
            streak = 0
        if detailed:
            daily.append({"date": session.date, "start": day_start, "profit": net,
                          "end": balance, "traded": traded,
                          "margin_rejected": rejected, "failed": failed})
    count = len(trades)
    result = {
        "candidate": candidate.name, "window": candidate.window,
        "side": "BUY" if candidate.side == 1 else "SELL", "rank": candidate.rank,
        "stop": candidate.stop, "target": candidate.target, "margin_mode": margin_mode,
        "loss_policy": candidate.loss_policy, "final": balance,
        "net": round(balance - config.start, 2), "peak": peak, "minimum": minimum,
        "trades": count, "wins": wins, "losses": losses,
        "win_rate_pct": 100.0 * wins / count if count else 0.0,
        "profit_factor": gross_wins / gross_losses if gross_losses else (float("inf") if gross_wins else 0.0),
        "max_drawdown_pct": max_dd, "active_days": active_days,
        "blocked_days": blocked_days, "target_days": target_days,
        "longest_target_streak": longest_streak, "failed": failed,
        "failure_reason": failure_reason, "first_trade_date": first_date,
        "first_trade_profit": first_profit,
        "passed_all_days": bool(not failed and target_days == len(sessions)),
    }
    if detailed:
        result["daily"] = daily
        result["trade_log"] = [
            {field: getattr(t, field) for field in t.__dataclass_fields__} for t in trades
        ]
    return result
