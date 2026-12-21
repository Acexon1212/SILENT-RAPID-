"""Statistical diagnostics for daily strategy outcomes.

All supplied sessions must be represented, including sessions with no trade.
This module estimates uncertainty; it does not establish predictive validity.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np


def daily_profitability_diagnostics(
    daily_net: Sequence[float],
    daily_target: float,
    *,
    block_length: int | None = None,
    bootstrap_replicates: int = 2_000,
    seed: int = 134,
    observed_sessions: int | None = None,
) -> dict:
    """Summarize daily net P/L and circular moving-block bootstrap intervals.

    The moving-block bootstrap preserves short-range dependence better than
    independently shuffling sessions. It remains an approximation and cannot
    correct selection bias, missing sessions, regime shifts, or bad fills.
    """
    values = np.asarray(daily_net, dtype=float)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("daily_net must contain at least one session")
    if not np.isfinite(values).all():
        raise ValueError("daily_net must contain only finite values")
    if not math.isfinite(float(daily_target)) or daily_target <= 0:
        raise ValueError("daily_target must be finite and positive")
    if block_length is None:
        block_length = min(5, int(values.size))
    if not 1 <= int(block_length) <= values.size:
        raise ValueError("block_length must be between 1 and session count")
    if int(bootstrap_replicates) < 100:
        raise ValueError("bootstrap_replicates must be at least 100")

    n = int(values.size)
    observed = n if observed_sessions is None else int(observed_sessions)
    if not 0 <= observed <= n:
        raise ValueError("observed_sessions must be between zero and calendar session count")
    observed_values = values[:observed]
    observed_hits = observed_values >= float(daily_target)
    hits = values >= float(daily_target)
    hit_count = int(hits.sum())
    hit_rate = float(hits.mean())
    mean_net = float(values.mean())
    # Wilson score interval remains informative when zero target hits occur,
    # unlike a nonparametric bootstrap that resamples only observed zeros.
    z = 1.959963984540054
    denominator = 1.0 + (z * z / n)
    center = (hit_rate + (z * z / (2.0 * n))) / denominator
    half_width = (
        z * math.sqrt(
            hit_rate * (1.0 - hit_rate) / n
            + (z * z) / (4.0 * n * n)
        ) / denominator
    )
    wilson_interval = [
        max(0.0, center - half_width),
        min(1.0, center + half_width),
    ]
    rng = np.random.default_rng(seed)
    block_count = int(math.ceil(n / block_length))
    means = np.empty(bootstrap_replicates, dtype=float)
    rates = np.empty(bootstrap_replicates, dtype=float)

    offsets = np.arange(block_length)
    for replicate in range(bootstrap_replicates):
        starts = rng.integers(0, n, size=block_count)
        indices = ((starts[:, None] + offsets[None, :]) % n).reshape(-1)[:n]
        sample = values[indices]
        means[replicate] = sample.mean()
        rates[replicate] = np.mean(sample >= daily_target)

    losing_streak = longest_streak = 0
    for value in values:
        if value < 0:
            losing_streak += 1
            longest_streak = max(longest_streak, losing_streak)
        else:
            losing_streak = 0

    profitable_days = int(np.count_nonzero(values > 0))
    target_days = hit_count
    losses = values[values < 0]
    return {
        "sessions": n,
        "observed_sessions": observed,
        "post_failure_zero_days": n - observed,
        "observed_target_days": int(observed_hits.sum()),
        "observed_target_hit_rate_pct": round(100 * float(observed_hits.mean()), 4) if observed else 0.0,
        "target": float(daily_target),
        "target_days": target_days,
        "missed_target_days": n - target_days,
        "target_hit_rate_pct": round(100 * hit_rate, 4),
        "target_hit_rate_wilson95_pct": [
            round(float(x) * 100, 4) for x in wilson_interval
        ],
        "target_hit_rate_wilson_assumption": "Independent Bernoulli sessions; reference interval only.",
        "target_hit_rate_ci95_pct": [
            round(float(x) * 100, 4) for x in np.quantile(rates, [0.025, 0.975])
        ],
        "mean_daily_net": round(mean_net, 5),
        "mean_daily_net_ci95": [
            round(float(x), 5) for x in np.quantile(means, [0.025, 0.975])
        ],
        "median_daily_net": round(float(np.median(values)), 5),
        "p05_daily_net": round(float(np.quantile(values, 0.05)), 5),
        "p95_daily_net": round(float(np.quantile(values, 0.95)), 5),
        "best_day_net": round(float(values.max()), 5),
        "worst_day_net": round(float(values.min()), 5),
        "profitable_days": profitable_days,
        "unprofitable_days": n - profitable_days,
        "average_loss_day_net": round(float(losses.mean()), 5) if losses.size else 0.0,
        "longest_consecutive_loss_days": longest_streak,
        "bootstrap": {
            "method": "CIRCULAR_MOVING_BLOCK",
            "block_length_sessions": int(block_length),
            "replicates": int(bootstrap_replicates),
            "seed": int(seed),
            "confidence_level": 0.95,
        },
        "evidence_grade": "INSUFFICIENT_SESSIONS" if n < 30 else "DESCRIPTIVE_ONLY",
        "limitations": [
            "Bootstrap intervals quantify sampling variation only; they do not prove future profitability.",
            "Intervals remain conditional on the supplied strategy, parameters, data source and cost model.",
            "Missing or unprocessed sessions must not be silently omitted or replaced with wins.",
            "Chronological holdout and independent execution-cost validation remain mandatory.",
        ],
    }
