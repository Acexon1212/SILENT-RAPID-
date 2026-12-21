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


## Broker-specific execution-cost and margin illustration

Public BTCDana pages list EURUSD contract size 100,000 and leverage 1:500. At an illustrative EURUSD price of 1.0667, the published indicative margin formula implies about USD 2.13 used margin for 0.01 lot, before fees. The simplified formula therefore does not itself block a $10 account from 0.01 lot, but the exact account margin calculation and minimum lot remain unverified.

The broker help centre describes a USD 15-per-lot opening handling fee, equivalent to USD 0.15 at 0.01 lot. A single public quote snapshot showed a 2.1-pip spread; it is not a historical spread estimate. For illustration only, if spread were 2.1 pips, slippage 0.2 pips per side, and the opening fee $15/lot, then a 0.01-lot round trip would cost about $0.40. At $0.10 per pip, netting $30 would require about 304 gross favorable pips. This is a scenario calculation, not a claim that such a move is available or capturable. Future simulations must replace the single quote with archived Bid/Ask observations.

Evidence:
- https://www.btcdana.com/products/quotes/EURUSD
- https://btcdana.zendesk.com/hc/en-us/articles/4575221992596-Trading-Instrument-Specifications
- https://btcdana.zendesk.com/hc/en-us/articles/360062007352-Understanding-Trading-Fees-on-BtcDana
- https://btcdana.zendesk.com/hc/en-us/articles/360061587132--11-BtcDana-Stop-Out-Guide-When-Trades-Are-Automatically-Closed
