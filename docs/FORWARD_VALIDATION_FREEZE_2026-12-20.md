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


## Implementation update — 2026-12-20

The pullback/reclaim candidate is now implemented in the main event-driven backtester as `build_pullback_reclaim_instructions` and `run_pullback_reclaim_backtest`. The replay CLI accepts `--strategy pullback_reclaim`, and the manual replay workflow runs the breakout baseline and pullback/reclaim candidate against the same normalized Bid/Ask tick archive, producing separate trade and daily-result CSVs.

The implemented rule is fixed as follows:

- Require at least 60 completed M5 bars and 120 completed M15 bars before evaluating a signal.
- Require M15 and M5 EMA20/EMA50 alignment in the same direction.
- Require at least one of the preceding three completed M5 bars to touch or cross the M5 EMA20.
- Require the latest completed M5 candle to reclaim EMA20, cross back relative to the previous candle's EMA20 relationship, and have a body at least 0.2 ATR(14).
- Place the stop beyond the preceding five-bar swing by 0.1 ATR(14); target is 1.5 times the stop distance.
- Replay with the same 250 ms latency, $0.02/side slippage, assumed $15/lot opening fee, 0.01 lot, 45-minute maximum hold, 13:00–17:00 WAT session, three-entry cap, 1% risk gate, 2% daily drawdown lock, and $1.25 net break-even trigger.

**Engineering validation:** GitHub Actions run 50611123626 completed successfully on commit `fde483cfbdf708d19110242bae80b891da599005`; Python compilation, unit tests, and Ruff checks passed. This validates code quality and deterministic unit tests only. It is not a strategy-performance result.

**Performance status remains INCONCLUSIVE.** The updated dual-strategy replay has not yet been run on a fresh archive. The existing December 15–18 data is seen data and can only be used for implementation smoke testing, not as forward validation. The sealed January 4–11 window remains reserved and must not be opened for tuning.
