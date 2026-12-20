# Experiment A — Regime-conditioned trade attribution

**Status:** implementation added; profitability not evaluated.

## Purpose

Attribute completed trades from existing strategies to the market conditions present at entry. This is diagnostic analysis only: it does not generate signals, alter entries, or optimize strategy parameters.

## Implementation

- `src/silent_rapid/regime.py` provides `RegimeTagger` and `summarize_trades_by_regime`.
- `examples/analyze_regimes.py` reads a chronological Bid/Ask tick CSV and a completed-trade outcomes CSV, then writes a grouped CSV report.
- `tests/test_regime.py` covers warm-up, causal classification, chronological ordering and trade attribution.

## Regime definitions

Each tick is compared with historical observations *before that tick*:
- Spread: prior rolling 50th / 75th / 95th percentiles → LOW / NORMAL / ELEVATED / EXTREME.
- Volatility proxy: absolute midpoint movement over the trailing lookback, bucketed against prior 33rd / 67th percentiles.
- Activity: number of ticks in the trailing activity window, bucketed against prior 33rd / 67th percentiles.
- Session: broad WAT reporting windows (ASIA_EARLY, EUROPE_MORNING, EUROPE_US_OVERLAP, US_LATE, ROLLOVER). These are approximate reporting buckets, not exchange-open guarantees; daylight-saving changes are not inferred.

The first `min_observations` samples are WARMUP and are not used to attribute trades. Thresholds are relative to the rolling history, not fixed price levels.

## Input format

Tick CSV required columns: `time_msc,bid,ask`. Optional: `last,volume,flags`. Ticks must be chronological.

Trade CSV required columns: `entry_time_msc,net_pnl`. Use actual completed outputs from SILENT RAPID's paper replay. Do not create a trade CSV from signals alone, and do not include future-derived features.

## Run

From the repository root, after installing the project:

```bash
python examples/analyze_regimes.py broker_ticks.csv completed_trades.csv \\
  --output regime_report.csv \\
  --min-observations 100 \\
  --volatility-lookback-ms 5000 \\
  --activity-window-ms 10000 \\
  --wat-offset-minutes 60
```

The report groups results independently by spread, volatility, activity and WAT session. It reports trade count, net P/L, average P/L and winning/losing trade counts. Independent grouping preserves larger sample sizes than a sparse four-way cross-tab.

## Interpretation and safeguards

- A positive bucket with very few trades is not evidence of an edge.
- Compare all buckets on chronological training data first; freeze any hypothesis before a fresh holdout.
- Do not tune thresholds against the final holdout.
- Keep commission, spread, slippage and latency in the underlying trade P/L.
- Do not treat this report as the $10-to-$50 challenge result; daily WIN / FAIL / UNRESOLVED outcomes remain a separate report.
- No real broker tick file and matching completed-trade file were available in this repository during implementation, so no regime profitability numbers are claimed.
