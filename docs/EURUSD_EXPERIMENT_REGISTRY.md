# EUR/USD Experiment Registry

| ID | Version | Question | Dataset | Status | Freeze / leakage rules |
|---|---|---|---|---|---|
| EURUSD-V1.0-MATH-001 | V1.0 | Verify pip value, margin and affordability arithmetic | Unit test vectors | Implemented; CI pending | Decimal arithmetic; no broker claims |
| EURUSD-V1.0-ACCOUNT-001 | V1.0 | Verify continuous account carry-forward and target lock | Deterministic unit tests | Implemented; CI pending | No daily reset of balance |
| EURUSD-V1.1-ORACLE-001 | V1.1 | Perfect-hindsight market opportunity upper bound | Audited Dukascopy Bid/Ask ticks | Blocked: data absent | Label every output PERFECT HINDSIGHT; never feed oracle into model |
| EURUSD-V1.1-CAUSAL-001 | V1.1 | Causal opportunity / feasible trade simulation | Audited ticks | Blocked: data absent | Decision-time information only |
| EURUSD-V2.0-BASELINE-001 | V2.0 | Rule-based baseline vs controls | Frozen chronological splits | Not started | Random/reversed/always-buy/always-sell/no-trade controls |

Every future experiment must record code commit, data manifest/checksum, date range, timezone, seed, costs, broker assumptions, parameters, exclusions, output hashes and whether its evaluation period has been inspected.
