# SILENT RAPID — Scalping Research Lessons and Next Experiments

**Date:** 2026-12-20  
**Scope:** Research and paper backtesting only. No automatic signal generator and no live execution.

## Decision

Do not add another indicator or copy a public scalping EA's entry rules yet. The current evidence says strategy configurations have not survived cost-aware out-of-sample tests. The next improvement should be better diagnosis of *when existing setups work or fail*, plus more conservative execution assumptions.

External repositories are engineering references, not proof of profitability. In particular, a repository's README or advertised backtest results are not independently verified here.

## What the current code can and cannot observe

Current SILENT RAPID ticks contain timestamp, Bid, Ask, Last, Volume and Flags. The current microstructure engine measures rolling spread median/p95 and midpoint velocity over 1s, 3s and 8s. The entry gate checks quote age, signal age, spread expansion, velocity and estimated reward-to-cost.

Important limitations:
- No Level 2 order-book depth or queue position is currently recorded.
- No reliable aggressor-side trade flow is derived from the current MT5 quote collector.
- The pre-trade cost estimator uses current spread as a proxy for exit spread.
- The tick replay accepts externally supplied trade instructions; this research round does not add automatic entry generation.
- The current fixed slippage assumption is not a calibrated distribution of broker fills.

Do not call an L1 quote imbalance, midpoint velocity, or tick count "order flow" or "queue imbalance". Those require additional data or careful qualification.

## Lessons from public repositories and documentation

### 1. hftbacktest — execution realism before strategy claims

Repository: https://github.com/nkaz001/hftbacktest  
Documentation: https://hftbacktest.readthedocs.io/en/latest/

Useful ideas:
- Separate feed latency, order-entry latency and order-response latency.
- Model queue position for passive limit orders where the data supports it.
- Distinguish full fills, partial fills and unfilled orders.
- Treat replayed market data as immutable: a simulated order does not change the historical book. The documentation explicitly warns that market impact is not represented and that the model assumes the strategy is small enough not to move the market.

Application to SILENT RAPID: preserve the current Bid/Ask replay, then add latency and fill uncertainty only when we have data to calibrate them. Do not assume every touched limit order fills.

### 2. NautilusTrader — event ordering and data granularity

Documentation:
- https://nautilustrader.io/docs/latest/concepts/backtesting/data-and-venues/
- https://nautilustrader.io/docs/latest/concepts/backtesting/execution-flow/
- https://nautilustrader.io/docs/latest/concepts/backtesting/fill-models/

Useful ideas:
- Match the simulation to the data available: L3 order-by-order, L2 aggregated depth, L1 bid/ask quotes, trade ticks, then bars.
- Process market state, strategy decisions and venue commands in a defined order.
- Model probabilistic limit fills and adverse slippage rather than assuming ideal fills.
- Keep liquidity consumption assumptions explicit because historical book data does not change when our simulated orders fill.

Application to SILENT RAPID: keep signal timestamp, quote timestamp, decision time and simulated fill time distinct. Ensure a signal cannot fill using a quote that existed before the order could have reached the broker.

### 3. Public XAUUSD scalper research repository — validation discipline, not its strategy

Repository: https://github.com/francomascareloai/EA_SCALPER_XAUUSD

Its README describes a research-only lab and emphasizes chronological walk-forward testing, block-bootstrap Monte Carlo, Probabilistic/Deflated Sharpe, Probability of Backtest Overfitting, placebo tests, adverse-only slippage and fail-closed handling of missing inputs. Its README also states that its public snapshot is not production-ready and makes no profit claim.

Application to SILENT RAPID: adopt the validation discipline, not its private implementation or any claimed scalping edge. A complex EA or large test count is not evidence of profitability.

## Next experiments — existing strategies only

Run these as separate, pre-registered experiments. Keep the original strategy rules as the control. Change one factor at a time and preserve all prior results.

### Experiment A — regime-conditioned performance

For each existing strategy, report results separately by:
- Spread bucket: below median, median-to-75th percentile, 75th-to-95th percentile, above 95th percentile.
- Volatility bucket, calculated causally from trailing returns/ranges.
- Session bucket in WAT, with exact boundaries declared before testing.
- Tick-activity bucket, based only on trailing tick arrival counts.

Question: is the strategy's edge concentrated in a measurable market condition, or does it lose after costs in every condition?

Do not choose the best bucket after seeing the final holdout. Use training data to define buckets, freeze them, then report the holdout unchanged.

### Experiment B — entry quality and adverse selection

For every historical signal from an existing strategy, measure the executable-side outcome after 250 ms, 1 s, 3 s and 8 s, using only quotes after the signal timestamp. Record:
- spread at signal and at each horizon;
- midpoint return and executable-side return;
- maximum favourable and adverse excursion;
- whether the move immediately reverses after entry;
- time until spread returns to its normal trailing range.

This diagnoses whether entries are late, are triggered during spread expansion, or are immediately adversely selected. These are diagnostics, not new automatic signals.

### Experiment C — cost sensitivity

Re-run each unchanged strategy with:
- observed historical Bid/Ask;
- measured adverse slippage where available, otherwise clearly labelled conservative scenarios;
- entry latency stress levels;
- commission from the exact broker/account specification;
- exit-time spread from the replayed quote, not a constant spread proxy.

Report a sensitivity table. A strategy that works only with zero slippage, zero latency or unrealistically tight spreads is rejected.

### Experiment D — statistical validation

Use chronological train/validation/test splits and walk-forward folds. Freeze all parameters before each holdout. Report:
- net expectancy per trade and per day;
- profit factor and drawdown;
- trade count and holding-time distribution;
- $10-to-$50 wins, $0 failures and unresolved days separately;
- confidence intervals using block bootstrap;
- placebo/shuffled-entry comparisons;
- multiple-testing adjustment / Probability of Backtest Overfitting where enough trials exist.

Do not optimize directly for one lucky $50 day. The daily challenge is won only when the replayed balance reaches $50 after costs; it fails only at $0. Days that end without either boundary must remain unresolved, not be relabelled as wins or failures.

## Data upgrade required before order-flow claims

The current L1 MT5 collector is not enough to calculate real queue imbalance, depth-weighted microprice, or order-book flow imbalance. If the selected broker exposes reliable market depth, build a separate optional L2 recorder and validate its timestamps and depth updates. If it does not, keep those features out rather than synthesizing them from Bid/Ask.

## Acceptance rule

No strategy is promoted because it has a high win rate, many trades, a visually attractive equity curve, or a good in-sample result. Promotion requires positive net expectancy after realistic costs across multiple chronological holdouts, stability across reasonable cost stress, adequate trade count, and no dependence on one exceptional day.

**Current verdict remains unchanged:** this research note improves the test plan; it does not establish profitability or report a new profitable backtest.
