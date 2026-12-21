# SILENT RAPID — XAUUSD Profitability Gate

**Review date:** 2026-12-21  
**Branch:** `xauusd-demo-preparation`  
**Purpose:** record the verified profitability blockers before any candidate is promoted.

## Executive finding

**No existing strategy is currently qualified to pursue the $30 net daily objective.** The original V13.4 notebook's own 245-session development aggregates show that every one of the 12 candidate/margin variants achieved the $30 daily target on only 0–2 sessions out of 245. This is not a small shortfall. The strongest saved development candidates still missed the daily target on at least 243 sessions.

These are source-reported historical development outputs, not independently reproduced GitHub results, not untouched out-of-sample evidence, and not TradeWill demo fills. They do not prove that every possible strategy is unprofitable. They do prove that the existing frozen V13.4 candidates have not demonstrated the stated daily objective.

## Source-reported V13.4 development outcomes

Account simulation assumptions in the original notebook: $10 initial balance, fixed 0.01 lot / 1 oz exposure, one continuous account, $30 net daily target, one trade per session for these candidates, no martingale, with fixed-margin and 1:500 leverage variants.

| Candidate | Margin model | Final balance | Peak balance | Trades | Wins | Losses | $30 target days | Failed |
|---|---|---:|---:|---:|---:|---:|---:|---|
| A — SESSION_EMA | Fixed | $177.76 | $177.76 | 17 | 11 | 6 | 2 / 245 | No |
| A — SESSION_EMA | Leverage | $177.76 | $177.76 | 17 | 11 | 6 | 2 / 245 | No |
| B — SESSION | Fixed | $174.98 | $174.98 | 20 | 12 | 8 | 2 / 245 | No |
| B — SESSION | Leverage | $174.98 | $174.98 | 20 | 12 | 8 | 2 / 245 | No |
| C — WICK60 | Fixed | $2.09 | $10.00 | 2 | 0 | 2 | 0 / 245 | Yes |
| C — WICK60 | Leverage | $20.38 | $42.52 | 10 | 4 | 6 | 0 / 245 | No |
| D — SESSION_RANGE | Fixed | $90.10 | $90.10 | 11 | 7 | 4 | 1 / 245 | No |
| D — SESSION_RANGE | Leverage | $90.10 | $90.10 | 11 | 7 | 4 | 1 / 245 | No |
| E — BELOW_EMA | Fixed | $59.56 | $59.56 | 7 | 5 | 2 | 0 / 245 | No |
| E — BELOW_EMA | Leverage | $23.06 | $23.06 | 5 | 3 | 2 | 0 / 245 | No |
| CONTROL | Fixed | $100.96 | $132.05 | 62 | 21 | 41 | 2 / 245 | No |
| CONTROL | Leverage | $100.96 | $132.05 | 62 | 21 | 41 | 2 / 245 | No |

The CONTROL's $32.05 giveback from peak to final balance also shows why final balance alone is insufficient. The daily objective is a per-session hurdle, not an aggregate-return target. A candidate that ends above $10 but misses almost every daily hurdle does not satisfy the programme objective.

## Independent 2024 opportunity diagnostic

The 178-session V16.1 Dukascopy proxy analysis is exploratory schedule-level path research, not a continuous account replay. It does not model affordability, margin, stop-out, sequential position overlap, or one-trade-per-day account constraints.

| Candidate | Scheduled opportunities | TP first | SL or gap first | Session close |
|---|---:|---:|---:|---:|
| F | 178 | 1 (0.6%) | 158 (88.8%) | 19 (10.7%) |
| G | 178 | 27 (15.2%) | 149 (83.7%) | 2 (1.1%) |
| H | 3,191 | 76 (2.4%) | 2,335 (73.2%) | 780 (24.4%) |

H timestamps overlap and are not independent account trades. Median MFE through first modeled exit was below median MAE for F, G and H. These results are a warning against promoting F/G/H, not a profitability estimate.

## Data recovery and replay gate

The V13 raw BI5 recovery workflow completed technically, but its own manifest reports only **15 complete BID/ASK date pairs out of 259 requested weekdays** (47 individual side files). The calendar audit therefore found 15 complete sessions against the expected 245, with `calendar_rule_match=false`. The downstream frozen replay workflow completed only by producing a blocked-status report; it did **not** run the candidate account replay.

- Raw recovery workflow: [50701843480](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50701843480)
- Calendar validation workflow: [50706546917](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50706546917)
- Frozen replay gate: [50706585967](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50706585967)
- Raw recovery artifact: `17398871053`
- Calendar artifact: `17398348581`
- Blocked replay artifact: `17397689969`

The workflow's green conclusion means the audit and artifact were generated successfully; it does not mean the 245-session dataset was recovered or that a strategy replay passed. The raw recovery manifest records repeated HTTP 503, connect-timeout and read-timeout responses from the Dukascopy source. No incomplete subset is to be used as a substitute for the required full sample.

## Current engineering verification

The latest research tests and Ruff workflow passed on commit `0ed85b4aa0cd89cb434b318d024929f3fa4d815b`. The MQL5 monitor compile workflow also passed with **0 errors and 0 warnings**. That compiled file is a read-only signal monitor: it does not submit, modify, or close trades. A successful compile is not a profitable strategy or an unattended trading EA.

## Required next research decisions

1. Do not promote A–E, CONTROL, F, G or H to demo execution based on the current evidence.
2. Preserve the failed/incomplete data-recovery artifacts and do not call 15/245 complete.
3. Recover an auditable 245-session source dataset, or freeze a separately labeled new dataset with explicit source/provenance and sufficient coverage. Do not tune on the 2024 validation period.
4. Before testing new strategy families, build a common sequential account replay and diagnostic report with realistic BID/ASK entry and exit, commission, spread, slippage, margin rejection, stop-out, no-overnight handling, and continuous balance.
5. Preregister strategy rules and compare them against CONTROL, random-entry and reversed-signal baselines. Use chronological development/validation/test partitions, walk-forward tests, cost stress, and uncertainty intervals.
6. Report daily $30 hit frequency, net expectancy, drawdown, worst loss streak, account failure/stop-out, affordability, and trade count. Do not optimize for a high target-hit percentage by hiding skipped or failed sessions.
7. Verify TradeWill's actual XAUUSD contract size, tick value, minimum volume, margin, commission, swap and execution conditions separately. BTCDana reference assumptions are not TradeWill specifications.

## Decision

**Status: NO STRATEGY PROMOTED. PROFITABILITY UNPROVEN. DATA PARITY BLOCKED.**

The next meaningful breakthrough must be a fully reproducible strategy replay with credible positive net expectancy and robust chronological out-of-sample evidence. The $30/day objective remains a research hurdle, not a promised return.

## Risk-budget incompatibility discovered in the frozen V13.4 assumptions

The V13.4 account model starts at **$10**, uses **0.01 lot / 1 oz exposure**, and models round-trip costs of **$0.35** ($0.15 entry fee + $0.15 exit fee + $0.05 exit slippage per ounce). A 1% risk budget on $10 is only **$0.10**. Therefore, the modeled round-trip cost alone is **3.5% of starting equity**, before any stop-distance loss. Under these assumptions, no 0.01-lot trade can satisfy a 1% total-risk budget, even with a zero price move.

This is an arithmetic result from the frozen notebook model, **not a verified TradeWill fee quote**. TradeWill's actual XAUUSD contract, commission, tick value and minimum volume must be inspected separately. The V13.4 replay now reports the modeled cost floor and per-trade planned risk as explicit diagnostics; it does not silently claim 1% risk compliance.

**Engineering decision:** do not combine the $10 starting balance, fixed 0.01 lot, the V13.4 cost assumptions and a 1% risk cap as if they were mutually compatible. The risk budget must be feasible before any candidate can qualify for demo evaluation.
