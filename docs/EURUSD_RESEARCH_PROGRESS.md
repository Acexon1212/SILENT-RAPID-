# EUR/USD Research Progress

**Current state:** V1.0 scaffold started; no historical EUR/USD results yet.  
**Official challenge:** $30 net every required valid trading day, 100% pass criterion, one continuous $10 account.

| Gate | Status | Evidence / next action |
|---|---|---|
| Isolated branch | STARTED | `eurusd-v1-research`; XAUUSD main untouched |
| EUR/USD config | IMPLEMENTED | `src/silent_rapid/eurusd/config.py` |
| Pip/margin arithmetic | IMPLEMENTED, CI not yet confirmed | `maths.py`; margin is a documented approximation |
| Continuous ledger | INITIAL IMPLEMENTATION | `account.py`; independent event-driven execution model and permanent missed-target state still required |
| Costs / margin diagnostics | INITIAL IMPLEMENTATION | `costs.py`, `margin.py`; no broker calibration |
| Dukascopy BI5 decoder | INITIAL IMPLEMENTATION | `dukascopy.py`; full downloader, manifests, recovery and archive validation not implemented |
| BTCDana EURUSD terms | PARTIALLY VERIFIED | Public contract size, tick, 1:500 leverage, $15/lot opening fee and 10% stop-out found; account minimum lot and exact account terms still unknown |
| Data archive / manifest | INITIAL ADAPTER IMPLEMENTED | Hourly Dukascopy downloader, explicit 404 handling, per-hour SHA-256 manifest; no archive downloaded or validated yet |
| V1.1 target arithmetic | IMPLEMENTED | Cost-aware gross-pip requirements and equal target partitions; scenario math only |
| V1.1 feasibility ceiling | BLOCKED | Requires audited historical Bid/Ask data and validated simulator |
| Multi-strategy / AI | NOT STARTED | Deliberately gated behind feasibility |

## Official daily challenge
A valid required day passes only if continuous-account realized net profit for that day is at least USD 30 after all costs. No-trade, losing and below-target days fail the official challenge. Continue the account chronologically after a miss where possible, but preserve the permanent FAILED flag. No resets or added capital. Missing-data days are separately reported and are not silently counted as wins, losses or no-trade days.

## Research milestones
Report 10%, 20%, 30%, 40%, 50%, 60%, 70%, 80%, 90%, 95%, 99%, and 100% target-day achievement. Only 100% passes the historical challenge.

## Important
No broker-valid pip/tick value, minimum lot, commission, spread distribution, margin, stop-out or execution restriction has yet been confirmed for BTCDana EUR/USD. The standard-contract arithmetic is a research convention only. No performance or target-day rate has been measured.
