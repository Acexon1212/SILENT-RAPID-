# Experiment A — Regime-conditioned trade attribution

**Status:** pipeline implemented; profitability not evaluated.

## Purpose

Attribute completed trades from existing strategies to market conditions present at entry, and compare the strategies independently. This is diagnostic analysis only: it does not generate signals, alter entries, or optimize strategy parameters.

## Implementation

- `src/silent_rapid/regime.py` provides `RegimeTagger` and `summarize_trades_by_regime`.
- `src/silent_rapid/replay.py` exports actual completed fills and daily challenge outcomes.
- `examples/run_tick_backtest.py` runs the supplied tick replay and writes both CSV files.
- `examples/analyze_regimes.py` attributes completed trades to conditions at entry and outputs strategy-level and regime-level summaries.
- Tests cover warm-up, causal classification, chronological ordering, strategy attribution, unresolved challenge days and CSV export.

## Regime definitions

Each tick is compared with historical observations *before that tick*:
- Spread: prior rolling 50th / 75th / 95th percentiles → LOW / NORMAL / ELEVATED / EXTREME.
- Volatility proxy: absolute midpoint movement over the trailing lookback, bucketed against prior 33rd / 67th percentiles.
- Activity: number of ticks in the trailing activity window, bucketed against prior 33rd / 67th percentiles.
- Session: broad WAT reporting windows (ASIA_EARLY, EUROPE_MORNING, EUROPE_US_OVERLAP, US_LATE, ROLLOVER). These are approximate reporting buckets, not exchange-open guarantees; daylight-saving changes are not inferred.

The first `min_observations` samples are WARMUP and are not used to attribute trades. Thresholds are relative to rolling history, not fixed price levels.

## Run the tick replay and export outcomes

Use genuine chronological broker Bid/Ask ticks and a separate CSV of pre-defined strategy instructions. The runner does not generate signals.

```bash
python examples/run_tick_backtest.py broker_ticks.csv strategy_instructions.csv \
  --value-per-price-unit-per-lot 1.0 \
  --commission-per-lot 0.0 \
  --slippage-per-side 0.0 \
  --latency-ms 50 \
  --trades-output completed_trades.csv \
  --daily-output daily_challenge.csv
```

Calibrate contract value, commission, slippage and latency from the intended broker/instrument. Zero defaults are not a valid cost assumption unless verified. The runner writes:
- `completed_trades.csv`: actual replay fills, costs, net P/L, strategy, entry/exit times and challenge balance after each trade.
- `daily_challenge.csv`: each WAT day’s result. Only a balance at or above $50 is WON; a balance at or below $0 is FAILED; a day ending between them is UNRESOLVED.

## Run regime and strategy attribution

Tick CSV required columns: `time_msc,bid,ask`. Optional: `last,volume,flags`. Ticks must be chronological. The trade CSV must be the actual replay export, not a hand-created file or a signal list.

```bash
python examples/analyze_regimes.py broker_ticks.csv completed_trades.csv \
  --output regime_report.csv \
  --min-observations 100 \
  --volatility-lookback-ms 5000 \
  --activity-window-ms 10000 \
  --wat-offset-minutes 60
```

The report groups results independently by strategy, spread, volatility, activity and WAT session. It reports trade count, net P/L, average P/L and winning/losing trade counts. Independent grouping preserves larger sample sizes than a sparse four-way cross-tab.

## Interpretation and safeguards

- A positive bucket with very few trades is not evidence of an edge.
- Compare strategies and buckets on chronological training data first; freeze any hypothesis before a fresh holdout.
- Do not tune thresholds against the final holdout.
- Keep commission, spread, slippage and latency in the underlying trade P/L.
- Do not treat this report as the $10-to-$50 challenge result; daily WIN / FAIL / UNRESOLVED outcomes remain separate.
- No real broker tick file and matching completed-trade instruction file were available in this repository during implementation, so no profitability numbers are claimed.
