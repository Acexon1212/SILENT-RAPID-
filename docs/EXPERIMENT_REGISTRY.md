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


| SR-DATA-MANIFEST-V161 | Immutable file + per-session SHA-256 manifest | 2024 V16.1 recovered M1 BID/ASK | 178 sessions, 202,920 rows; dataset SHA-256 25a013b53fda41f6e8ebb34c799004fcd71aeb357f66077bce515bcbd1fa2278 | PASS: manifest artifact 17395111188; artifact digest 0c0a70fc2b0bd767571e1fe0edb622845401b1f378237c3db1dbb02f238fd617 | Proxy-feed provenance caveat remains |
| SR-V13.4-SPEC-RECOVERY | Extract frozen A–E and CONTROL definitions | Original notebook cells 48A/48B/49A | Six unchanged candidate tuples documented | SPEC RECOVERED; execution not yet reproduced | Requires original V8 feature pickle / exact feature pipeline and 245-session data |


| SR-V16-OPPORTUNITY-2024 | Causal-entry / forward-outcome anatomy for frozen F/G/H | 178 included 2024 sessions; immutable dataset SHA-256 25a013b53fda41f6e8ebb34c799004fcd71aeb357f66077bce515bcbd1fa2278 | F: 1/178 TP-first, 158 SL-first, 19 session-close; G: 27/178 TP-first, 149 SL-first, 2 close; H: 76/3,191 TP-first, 2,335 SL-first, 780 close | Exploratory forward-label anatomy, not account replay | Completed; report docs/V16_OPPORTUNITY_ANATOMY_2024.md; no margin/affordability/account survival |
| SR-V13.4-SPEC-2024 | Freeze and document source-derived V13.4 candidate definitions | Original notebook cells 31, 32, 36, 45, 51, 54, 60, 61, 64 | A–E/CONTROL formulas, causal M5/M15 pipeline and ranking semantics recovered; no P/L replay | Source audit | Spec recovered; replay blocked on original 245-session quote/feature parity |


| SR-V13.4-SAVED-245 | Original V13.4 A–E/CONTROL account results | Notebook cell 64; source-reported 245-session sample | 12 candidate/margin variants; target days 0–2; zero complete challenge passes; see V13_4_FROZEN_CANDIDATE_SPEC.md | Historically selected development results | Saved baseline recorded; independent reproduction pending |
| SR-V13.4-GITHUB-ENGINE | Implement causal features, frozen replay and result exporter | Source-derived notebook rules; synthetic test fixtures | Feature builder, rank semantics, execution, immutable account rules and all-candidate report runner implemented; 114 tests passed | Software implementation verification, not strategy validation | Code complete for first replay; 245-session raw data and row-level feature parity pending |
| SR-V16-161-RECOVERY-TRY2 | Recover original V16 48 missing dates | Dukascopy BI5; partial cache seed | 27/48 recovered; 21 still missing; parity replay not run | Data engineering / incomplete | Artifact 17396477907 retained; independent V13 recovery proceeds |
| SR-V13-245-DATA-RECOVERY | Recover source-derived original V13 development calendar and full-day BID/ASK | Dukascopy XAUUSD BI5, 2025-12-23 to 2026-12-18 | 259 weekdays requested; raw recovery workflow 50701843480 in progress | Data engineering | Calendar audit and full-day completeness gates run after recovery |
