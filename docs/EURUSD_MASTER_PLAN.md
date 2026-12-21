# SILENT RAPID — EUR/USD Master Plan

**Programme:** EUR/USD quantitative research, isolated from XAUUSD  
**Branch:** `eurusd-v1-research`  
**Starting simulated capital:** USD 10, one continuous account  
**Mandatory daily net objective:** USD 30  
**Official historical challenge pass rate:** 100% of required valid trading days  
**Mode:** research and simulation only; no broker credentials or live orders

## Official success criteria (amendment)
- The balance carries forward chronologically. No daily account resets, deposits or combining separate simulations.
- The account must make at least USD 30 net new realized profit on every required valid trading day.
- Day 1 minimum closing balance USD 40; Day 2 USD 70; Day 3 USD 100; Day 5 USD 160; Day 10 USD 310; Day 20 USD 610; Day 30 USD 910; Day 100 USD 3,010; Day 250 USD 7,510.
- A no-trade day, losing day, break-even day or positive day below USD 30 is a missed target and permanently fails that historical challenge. Continue the same account simulation afterward where possible and mark the challenge FAILED.
- Zero balance, broker stop-out or inability to continue because of insufficient margin is failure. Record insufficient-margin events separately.
- Missing/corrupt historical data is not a pass, fail or no-trade observation; flag it separately and exclude it from valid-day scoring under the frozen data-completeness policy.
- Report target-day rate against all required valid sessions, not only sessions selected by the strategy. Also report eligible and traded subsets as secondary diagnostics.
- 10%, 20%, 30%, 40%, 50%, 60%, 70%, 80%, 90%, 95%, 99% are intermediate research milestones only. Only 100% passes the official historical challenge.
- A historical pass is not a guarantee of future performance.

## Execution and research constraints
- Preserve all XAUUSD notebooks, data, frozen candidates, assumptions and results. Never overwrite them.
- EUR/USD has separate configuration, data manifests, experiments, results and reports.
- No deposits, daily account resets, martingale, recovery escalation or overnight positions.
- One open position maximum; sequential BUY/SELL trades permitted.
- Stop opening new positions once realized daily net profit reaches USD 30.
- Include spread, commission, slippage, execution delay and rejected/missed fills in every executable result.
- No-trade days count as missed daily objectives.
- Perfect-hindsight opportunity analysis must be isolated from causal predictive features and labelled **PERFECT HINDSIGHT**. Oracle information must never enter predictive models or execution decisions.
- A mandatory objective is not permission to force entries, violate approved risk limits or fabricate fills.

## Research gates
1. **V1.0 — instrument and account arithmetic:** EUR/USD config, broker evidence register, pip/margin calculations, cost interfaces, stop-out model, affordability matrix, data adapter contract, continuous ledger, unit tests.
2. **V1.1 — feasibility ceiling:** perfect-hindsight and executable-side opportunity bounds; one-trade and sequential-trade structures; fresh-$10 daily diagnostics; continuous-$10 chronological diagnostics; margin, stop-out, survival and target-every-day analysis.
3. **V2.0 — market intelligence and multi-strategy baselines:** session distributions, causal regimes, specialised strategy prototypes, strategy selection, risk and daily objective engine, controls.
4. **AI only after gates:** chronological training, train-only transforms, purged labels, calibrated probabilities, untouched holdout.

## Critical interpretation
USD 30 on USD 10 is a 300% net gain relative to initial capital on Day 1. The research must not assume it is achievable. A leverage scenario is not broker availability, and arithmetic affordability is not proof that an order would be accepted. The primary 1:500 scenario and 1:100, 1:200, 1:1000, 1:2000 comparisons are simulations until verified.

## Existing XAUUSD research
The original `SILENT_RAPID.ipynb` and Gold V13/V14/V16 work remain unchanged on `main`. Prior Gold findings are methodological references only. Do not transplant Gold pip/contract/fee/spread assumptions to EUR/USD.
