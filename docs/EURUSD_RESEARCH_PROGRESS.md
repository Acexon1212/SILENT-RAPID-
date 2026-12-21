# EUR/USD Research Progress

**Current state:** EURUSD research foundation merged into `main`; scheduled independent-market data watcher active.  
**Broker target:** TradeWill MT5 demo, server `TradewillGlobal-Server`.  
**Official challenge:** $30 net every required valid trading day, 100% pass criterion, one continuous $10 account.

| Gate | Status | Evidence / next action |
|---|---|---|
| EURUSD research foundation | MERGED | Pull request #1 squash-merged into `main`; XAUUSD dashboard/status file preserved |
| EUR/USD config | IMPLEMENTED | `src/silent_rapid/eurusd/config.py` |
| Pip/margin arithmetic | IMPLEMENTED, generic assumptions only | `maths.py`; margin approximation must be checked against MT5 |
| Continuous ledger | INITIAL IMPLEMENTATION | `account.py`; event-driven fills, margin path, ruin and permanent missed-target scoring still need expansion |
| Costs / margin diagnostics | INITIAL IMPLEMENTATION | `costs.py`, `margin.py`; no TradeWill calibration |
| Dukascopy BI5 decoder | BASIC IMPLEMENTATION | `dukascopy.py`; synthetic tests plus one live-source smoke run |
| Hourly archive adapter | IMPLEMENTED | `archive.py`; atomic files and SHA-256 per-hour manifests |
| Scheduled data watcher | ACTIVE; first run SUCCESS | [Run 50718501219](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50718501219); 3 UTC hours, 12,797 ticks total, 0 missing/invalid hours |
| First data smoke-test artifact | CAPTURED | 68,291-byte artifact; 30-day retention; three-hour sample is not a historical research dataset |
| TradeWill broker assumptions | CORRECTED / MOSTLY UNKNOWN | `docs/EURUSD_BROKER_ASSUMPTIONS.md`; old BTCDana terms are explicitly non-transferable |
| TradeWill MT5 read-only probe | IMPLEMENTED; MANUAL SECRET GATE | `scripts/mt5_demo_probe.py`, workflow and identity guard tests; waiting for owner to add GitHub Actions secrets |
| V1.1 target arithmetic | IMPLEMENTED | Cost-aware gross-pip requirements and equal target partitions; scenario math only |
| V1.1 feasibility ceiling | BLOCKED | Requires audited historical Bid/Ask data and validated event-driven simulator |
| Multi-strategy / AI | NOT STARTED | Deliberately gated behind feasibility and baselines |

## Official daily challenge

A valid required day passes only if continuous-account realized net profit for that day is at least USD 30 after all costs. No-trade, losing and below-target days fail the official challenge. Continue the account chronologically after a miss where possible, but preserve the permanent FAILED flag. No resets or added capital. Missing-data days are separately reported and are not silently counted as wins, losses or no-trade days.

## Research milestones

Report 10%, 20%, 30%, 40%, 50%, 60%, 70%, 80%, 90%, 95%, 99%, and 100% target-day achievement. Only 100% passes the historical challenge.

## Important

No TradeWill account-specific contract size, tick value, minimum lot, commission, spread distribution, leverage, margin, stop-out or execution restriction has been confirmed. Do not reuse BTCDana figures as TradeWill settings. No strategy profitability or daily-target achievement rate has been measured.
