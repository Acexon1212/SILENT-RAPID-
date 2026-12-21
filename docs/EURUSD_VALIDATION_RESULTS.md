# EUR/USD Validation Results

**Status: No validation run completed.**

Validation must use chronological data separation (initial proposal: 60% development, 20% validation, 20% untouched final evaluation) or nested walk-forward with a sealed final holdout. Once the final period is inspected, mark it examined and do not call it untouched again.

Report net-of-cost results, all valid sessions, actual traded sessions, no-trade days, missing-data days, drawdown, floating-equity drawdown, ruin and untradeable probabilities, margin blocks, stop-outs and 30/60/90/180/250-session survival. Stress spread, slippage, commissions, delay, missed fills and starting dates. Do not recommend live deployment from historical backtests.
