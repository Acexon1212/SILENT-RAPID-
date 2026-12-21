# EUR/USD Experiment Registry

| ID | Version | Question | Dataset | Status | Freeze / leakage rules |
|---|---|---|---|---|---|
| EURUSD-V1.0-MATH-001 | V1.0 | Verify pip value, margin and affordability arithmetic | Unit test vectors | Implemented; CI not yet confirmed | Decimal arithmetic; no broker claims |
| EURUSD-V1.0-ACCOUNT-001 | V1.0 | Verify continuous account carry-forward and target lock | Deterministic unit tests | Initial implementation; challenge-state tests required | No daily balance reset; missed-target flag must persist |
| EURUSD-V1.1-ORACLE-001 | V1.1 | PERFECT HINDSIGHT opportunity ceiling for $30 every valid day | Audited Dukascopy Bid/Ask ticks | Blocked: data absent | Oracle only; never feed future knowledge into causal models |
| EURUSD-V1.1-CAUSAL-001 | V1.1 | Causal executable feasibility and target-every-day test | Audited ticks + cost/execution assumptions | Blocked: data absent | Decision-time information only; no look-ahead |
| EURUSD-V1.1-CONTINUOUS-001 | V1.1 | Continuous $10 account, daily $30 target, permanent challenge failure after first miss | Audited chronological ticks | Blocked: simulator/data absent | No reset/deposit; same balance path |
| EURUSD-V2.0-MULTI-001 | V2.0 | Multi-strategy regime-aware system vs controls | Frozen chronological splits | Not started | Random/reversed/always-buy/always-sell/no-trade controls |

Every future experiment must record code commit, data manifest/checksum, date range, timezone, seed, costs, broker assumptions, parameters, exclusions, output hashes and whether its evaluation period has been inspected.

## Official score
Primary denominator: all required valid trading days in the frozen historical evaluation calendar with complete, auditable data. A day is a target hit only when same-day net realized P&L is at least USD 30. A no-trade day is a miss. Missing/corrupt data is a separate excluded observation with explicit count and reason. Eligible/traded-only rates are secondary and cannot replace the primary rate.
