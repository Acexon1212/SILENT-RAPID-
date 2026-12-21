# EUR/USD Feasibility Results

**Status: NOT RUN — no historical EUR/USD dataset has been audited.**

**Official objective:** at least USD 30 net realized profit on every required valid trading day, from one continuous USD 10 account, without resets or deposits. Official historical pass criterion: 100%. A single missed target permanently marks that challenge run FAILED; continue measuring the same account afterward where possible.

No $30-target feasibility rate, profitability, account survival probability, margin-block rate or time-to-target result is available. This file must not be interpreted as a zero-result or as evidence of impossibility.

The first V1.1 report must separately present:
1. **PERFECT HINDSIGHT** opportunity ceiling (upper-bound exploration only; never predictive evidence).
2. Executable-side cost-aware event simulation.
3. Fresh $10 independent daily diagnostics (separate diagnostic only, not official continuous challenge).
4. One continuous $10 account carried chronologically, with permanent failure after first missed required day.
5. Leverage and lot affordability matrix.
6. Single-trade and sequential-trade target partitions.
7. Margin / stop-out / ruin / untradeable-state analysis.
8. All valid sessions, no-trade days, below-target days, and missing-data days reported separately.
9. Daily target-day milestone ladder: 10%, 20%, 30%, 40%, 50%, 60%, 70%, 80%, 90%, 95%, 99%, 100%; only 100% is an official historical pass.

Do not claim exhaustive impossibility from a finite set of sampled entries or target partitions. A perfect-hindsight result is not a causal strategy result and cannot validate future performance.


## V1.1 deterministic target arithmetic (not a market result)

The new feasibility module calculates gross favorable pips needed to achieve a specified net USD target after modeled spread, round-trip commission and two-sided slippage. It also enumerates equal-net target partitions (1, 2, 3, 4, 5, 6, 10, 15 and 30 trades).

These calculations are parameterized scenarios. They do not establish that the market supplies the required movement, that entries/exits can capture it, or that the account can afford the selected lot size. No broker values are confirmed and no historical opportunity ceiling has been measured.
