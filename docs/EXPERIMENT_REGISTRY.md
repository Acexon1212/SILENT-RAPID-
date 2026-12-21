# Experiment Registry

Every experiment receives a unique ID and immutable strategy/data/code references. Failed, inconclusive, and interrupted runs remain listed.

| ID | Experiment | Strategy/data | Result | Classification | Status |
|---|---|---|---|---|---|
| SR-V14-ORACLE | Perfect-hindsight market opportunity upper bound | 245 sessions, oracle future path | 245/245 target days; 246 trades; final $7,360 from $10 | Perfect hindsight | Historical source-reported; not predictive |
| SR-V15.1 | 4,608 continuous configurations | 245-session development sample | 47 profitable accounts; zero profitable in both separate periods | Exploratory / selected | Historical source-reported |
| SR-V16-161 | Frozen F/G/H on original partial 2024 sample | 161 sessions | F $4.45/3 trades; G $3.88/44 trades; H $2.30/2 trades; zero target days | Frozen historical validation | Notebook output; independent parity not established |
| SR-V16.1-178 | Standalone F/G/H replay | 178 recovered 2024 sessions | All six margin/candidate combinations ended below $10; see V16_2024_REPLAY_RESULTS.md | Independent replay, parity unverified | Completed; preserve unchanged |
| SR-DATA-178 | 2024 BID/ASK recovery | Dukascopy M1 proxy | 178 included, 81 missing, 3 inactive | Data engineering | Completed with gaps |
| SR-EMA-OOS-DEC08 | EMA pullback OOS diagnostic | 2026-12-08 to 14 | Negative expectancy and net result | Exploratory diagnostic | Failed |
| SR-SNIPER-DEC01 | Tick sniper diagnostic | 2026-12-01 to 02 | Raw signals lost; strict risk gate rejected entries | Exploratory diagnostic | Failed |
| SR-SNIPER-DEC15 | Tick sniper diagnostic | 2026-12-15 to 19 | No trades; risk rejections; one day lacked ticks | Exploratory diagnostic | Inconclusive/failed |

## Required record for every new run

Objective; strategy version; dataset manifest/hash; source/code commit; sessions available/evaluated; starting/final/peak/minimum balance; closed and floating-equity drawdown; trades/win rate/profit factor/average net trade; target achievements/missed/inactive/margin-blocked days; stop-outs/untradeable states; longest target streak; challenge pass/fail; execution assumptions; limitations; and next decision.

Do not overwrite earlier rows. Append a new row and link its full report/artifact.


| SR-V134-SOURCE-AUDIT | Extract V13.4 A–E/CONTROL definitions from notebook cells 48A–48B and 49A | Original notebook source; 245-session data not currently available | Six frozen configurations; causal filter formulas and rank semantics documented; no new P/L run | Source audit only; no independent parity | Complete source extraction; implementation blocked on feature/data and execution parity gates |
