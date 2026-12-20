# SILENT RAPID — Master Research Plan

**Status:** active research programme; no live execution.  
**Official objective:** XAUUSD, BTCDana reference, $10 initial equity once, fixed 0.01 lot, 1:500 leverage, and $30 net new profit on every required trading session.

## Governing account rules

- One continuous account; no resets, deposits, account aggregation, or martingale.
- BUY and SELL allowed; one open position at a time; sequential trades allowed.
- No overnight positions. Stop opening trades once daily net profit reaches $30.
- Cap each final take-profit to the remaining daily net objective after all costs.
- Zero/negative balance, broker stop-out, and missed required daily target are failures. Continue recording where possible.
- Insufficient margin rejects an entry. Report positive but untradeable balances.
- Fixed 0.01 lot and 100 oz per standard lot; leverage does not change price P/L.
- Research-only. No broker orders or live deployment.

Required balance after N successful required sessions is $10 + $30 × N (e.g. $7,360 after 245 sessions). This is a hurdle calculation, not a forecast.

## Research classifications

1. Perfect hindsight/oracle — descriptive upper bound only; never a predictor.
2. Exploratory development — feature and strategy discovery.
3. Historically selected — chosen using historical results; selection bias remains.
4. Frozen historical validation — parameters frozen before a defined historical test.
5. Untouched out-of-sample — no strategy/model selection on that period.
6. Forward demo — point-in-time demo evidence with broker-specific fills.

Never merge these categories in one headline performance figure.

## Programme phases

1. Historical data engine and immutable provenance.
2. Broker execution model and stress tests.
3. Causal opportunity anatomy, including winners and losers.
4. Objective price-action/SMC definitions and statistical tests.
5. Quantitative strategy families and random/reversed/control baselines.
6. Causal multi-timeframe alignment.
7. Small-account survival and first-trade affordability.
8. Sequential daily target allocation and profit-locking.
9. Exit/risk management.
10. Interpretable ML baselines, then justified complex models.
11. Point-in-time external market intelligence.
12. Frozen unseen validation, walk-forward, Monte Carlo, cost stress, and forward demo.

## Immediate execution order

1. Preserve the existing 178-session replay and artifacts.
2. Record immutable dataset and result checksums.
3. Reconstruct the original 161-session calendar from notebook outputs and test a date-subset replay. The original quote archive/hash is not currently present; label quote-level parity unverified.
4. Recover the original 245-session V15.1 development inputs/schedule manifest. The notebook reports a zero-mismatch schedule assertion, but the underlying runtime market data and feature tables are not in the repository.
5. Recover missing historical dates with bounded retries and cached immutable source files.
6. Reconstruct V13.4 A–E and CONTROL only after their indicator and execution definitions are recovered.
7. Build reusable automated experiments and registry.
8. Begin causal opportunity, price-action, quant and ML research only with chronological data controls.

## Acceptance standard

A successful software run is not a successful trading strategy. No strategy is promoted based on a single profitable period. Every result includes data coverage, all costs, margin rejections, drawdowns, target days, failures, limitations, and a reproducible dataset/version reference.
