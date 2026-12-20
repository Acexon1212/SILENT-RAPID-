# SILENT RAPID — Forward Validation Freeze

**Freeze created:** 2026-12-20 UTC  
**Research status:** candidate not approved  
**Execution status:** paper research only; no broker orders

## Candidate status at freeze

1. **M15 EMA20/EMA50 + M5 20-bar breakout:** rejected as a $10-account candidate. In the 2026-12-15 to 2026-12-18 replay, eight generated signals were all rejected by the 1% risk gate. Estimated stop risk was approximately $4.48–$6.77 against a $0.10 budget.
2. **M15/M5 EMA pullback/reclaim:** exploratory only. A small screening replay showed negative mean and median normalized R and stop-risk estimates far above the $0.10 budget. It is not approved and must not be described as profitable.

The December 1–2 and December 15–18 samples are considered **seen data**. They must not be presented as out-of-sample validation for any rules selected after reviewing them.

## Sealed forward window

- **Holdout start:** 2027-01-04 00:00 UTC
- **Holdout end:** 2027-01-11 00:00 UTC (exclusive)
- **No parameter changes after opening this window.**
- Do not inspect interim results and then alter the strategy while continuing to call the same window a holdout.
- If the candidate or execution assumptions change, retire this holdout and register a new future window.

The date window is deliberately in the future relative to this freeze. It must not be backfilled with earlier data.

## Frozen evaluation rules

- Use only completed M5 and M15 candles; no look-ahead.
- Replay chronological Bid/Ask ticks and include spread, latency, adverse slippage, fees and realistic exit-side pricing.
- Report signal count, fills, skipped signals, risk rejections, net P/L, win rate, profit factor, expectancy in R, median R, maximum drawdown, MAE/MFE and daily outcomes.
- Keep maximum risk at **1% of current starting-day equity per trade** and daily drawdown lock at **2%**. Never disable these controls to increase trade count.
- Keep the maximum of three entries per WAT day and 13:00–17:00 WAT session unless a *new* protocol is registered before the holdout begins.
- A day with no valid data must be reported as **NO_DATA**, not as a zero-trade trading day.
- Missing broker calibration must be shown as a limitation. Dukascopy data is not BtcDana executable pricing.

## Promotion criteria

A strategy is not promoted based on a positive dollar sum or one short window. At minimum it must:
1. Have positive net expectancy in R after all modelled costs on the sealed holdout.
2. Have profit factor above 1 after costs and no evidence that the result depends on one outlier trade.
3. Respect the 1% per-trade and 2% daily drawdown constraints with zero risk-limit bypasses.
4. Show enough trades and multiple market conditions to support a meaningful estimate; if sample size is inadequate, outcome is **INCONCLUSIVE**.
5. Pass a separate broker-specification and minimum-lot affordability check before any claim of account-level executability.

## Current hard blocker: minimum lot and fee assumptions

The working assumptions are 0.01 lot, $100 per $1 price move per 1.00 lot, and $15/lot opening fee. If the $15/lot fee is charged as modelled, the opening fee alone is $0.15 at 0.01 lot, greater than the $0.10 risk budget on $10 before price movement. These fee and contract assumptions remain unverified. Dollar-level challenge results therefore remain **not broker-valid** until the actual fee basis, contract size, tick value, minimum volume and margin are independently confirmed.

## Decision vocabulary

- **PASS:** all promotion criteria met with sufficient sample and calibrated costs.
- **FAIL:** evidence contradicts the required edge or risk limits.
- **INCONCLUSIVE:** insufficient sample, missing data, or unresolved execution assumptions.
- **NO_DATA:** market/archive did not provide valid observations for the date.

This freeze is intended to prevent repeated retuning on the same small sample. A new strategy idea requires a new version and a new future holdout.
