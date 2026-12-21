# Failed and Inconclusive Experiments

This file preserves negative evidence. Add new rows; do not delete failed experiments when code changes.

| Experiment | Dataset / period | Outcome | Interpretation |
|---|---|---|---|
| V2 account configurations | Historical development | 1,152 configurations; no successful solution | No candidate established the objective |
| V8.1 continuous simulations | Historical development | 1,008 simulations | No complete challenge pass established |
| V9 continuous configurations | Historical development | 5,040 configurations; 14 profitable accounts; zero full passes | Positive terminal balance did not imply challenge success |
| V12 reserve protection | Historical development | 4,536 configurations; no complete solution | Reserve rules did not solve full challenge |
| V15.1 | 245-session development | 4,608 configurations; 47 profitable accounts; zero profitable in both independent periods | Strong period sensitivity / selection risk |
| V16 notebook | 161 included 2024 sessions | F/G/H all ended below $10; zero $30 target days | Frozen candidates failed this historical sample |
| V16.1 standalone | 178 included 2024 sessions | All six F/G/H × margin-mode runs ended below $10 | Expanded replay also negative; parity remains unverified |
| EMA pullback OOS | 2026-12-08 to 14 | 164 trades, net -$68.751, PF 0.743 | Negative expectancy |
| EMA spread/skip variants | 2026-12-08 to 14 | All tested variants negative | Entry filtering did not establish edge |
| Tick sniper | 2026-12-01 to 02 | 3 raw entries, all losses; strict 1% risk gate rejected signals | Small-account risk budget incompatible with observed stop distances/costs |
| Tick sniper | 2026-12-15 to 19 | 0 trades; risk rejections; Dec 19 had no ticks | No evidence of a working strategy |

Negative outcomes remain part of the research record. A new version may address a diagnosed implementation flaw, but it must not erase the old run or relabel the old result.


| SR-V16-161-CALENDAR | Reconstructed original V16 161-date calendar vs V16.1 archive | Aborted before strategy replay: only 113/161 original included dates were present; 48 original dates missing | Not a strategy failure; the dataset mismatch blocks a valid comparison. Targeted 48-date recovery started in run 50697208989 |


| SR-V16-RECOVERY-48-TRY1 | Recover the 48 original 2024 V16 dates | 11/48 dates recovered; 37 remained MISSING_DOWNLOAD after HTTP 503/ReadTimeout | Data recovery attempt incomplete; workflow's initial success condition was too permissive. Artifact 17395667575 retained as cache seed; strict 48-date retry is running |
| SR-V16-161-PARITY-TRY1 | Combine original 161 dates and replay F/G/H | Stopped at dataset construction because 37 of 48 required dates were absent | No strategy replay performed; incomplete dataset rejected. Retry only after strict recovery passes |


| SR-V16-RECOVERY-48-TRY2 | Retry original 48 dates using partial cache, 2 workers and 5 attempts | 27/48 recovered; 21 still missing (mostly July 2024 and several May/June/August dates) | Still incomplete; strict count gate prevented parity replay. Artifact 17396477907 retained for another bounded retry after independent V13 recovery |


| SR-V13.4-SAVED-245 | Original V13.4 A–E/CONTROL candidate challenge | Notebook cell 64 source-reported 245-session development sample | All 12 candidate/margin variants achieved only 0–2 daily $30 targets; none passed the 245-session challenge | Historically selected development candidates failed the continuous daily-target objective; independent GitHub reproduction remains pending |
