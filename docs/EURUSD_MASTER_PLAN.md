# SILENT RAPID — EUR/USD Master Plan

**Programme:** EUR/USD quantitative research, isolated from XAUUSD  
**Branch:** `eurusd-v1-research`  
**Starting simulated capital:** USD 10, continuous account  
**Daily net target:** USD 30; desired target-day rate 50–70% (hypothesis only)  
**Mode:** research and simulation only; no broker credentials or live orders

## Governing rules
- Preserve all XAUUSD notebooks, data, frozen candidates, assumptions and results. Never overwrite them.
- EUR/USD has separate configuration, data manifests, experiments, results and reports.
- No deposits, daily account resets, martingale, recovery escalation or overnight positions.
- One open position maximum; sequential BUY/SELL trades permitted.
- Stop opening new positions once realized daily net profit reaches USD 30.
- Include spread, commission, slippage and execution delay in every executable result.
- No-trade days are valid USD 0 outcomes and remain in the primary all-valid-session denominator.
- Missing-data sessions are excluded from success/failure counts and reported separately.
- Perfect-hindsight opportunity analysis must be isolated from causal predictive features and labelled **PERFECT HINDSIGHT**.

## Research gates
1. **V1.0 — instrument and account arithmetic:** EUR/USD config, broker evidence register, pip/margin calculations, cost interfaces, stop-out model, affordability matrix, data adapter contract, continuous ledger, unit tests.
2. **V1.1 — feasibility:** causal-independent upper-bound diagnostics, one-trade and sequential target structures, fresh-$10 daily diagnostics, continuous-$10 chronological diagnostics, margin and survival reports.
3. **V2.0 — market intelligence and rule-based baselines:** session distributions, causal regimes, simple entry prototypes, risk and daily objective engine, controls.
4. **AI only after gates:** chronological training, train-only transforms, purged labels, calibrated probabilities, untouched holdout.

## Critical interpretation
USD 30 on USD 10 is a 300% gain relative to initial capital for a target day. The research must not assume it is achievable. A leverage scenario is not broker availability, and arithmetic affordability is not proof that an order would be accepted. The primary 1:500 scenario and 1:100, 1:200, 1:1000, 1:2000 comparisons are simulations until verified.

## Existing XAUUSD research
The original `SILENT_RAPID.ipynb` and Gold V13/V14/V16 work remain unchanged on `main`. Prior Gold findings are methodological references only. Do not transplant Gold pip/contract/fee/spread assumptions to EUR/USD.
