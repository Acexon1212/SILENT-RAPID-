# V16 baseline reproduction — implementation gap register

**Status:** source inspection only; no strategy replay has been run by this document.

## Active scope

This is the original V16 research objective, not the later Mode D proposal:

- XAUUSD, BtcDana research assumptions
- $10 initial equity once
- $30 net daily target
- fixed 0.01 lot; 1:500 leverage
- BUY and SELL permitted
- at most one open position; sequential trades allowed
- no martingale, deposits, resets or overnight positions
- include spread, slippage, fees, margin and stop-out
- stop new entries when the daily net target is achieved
- missed days carry the actual remaining equity forward
- research/paper only; no order execution

## Repository inspection findings

### 1. The current challenge class is not the V16 $30 account model

At main, `src/silent_rapid/challenge.py` identifies itself as a daily $10-to-$50 paper challenge. Its docstring says to create a fresh instance for each daily challenge. It tracks a daily balance and terminal WIN/FAIL state.

### 2. The current event-driven replay resets the account each day

The current `run_backtest` implementation in `src/silent_rapid/backtest.py` creates a new `DailyChallenge` when the day key changes, using configured starting_balance, target_balance and failure_balance. This is suitable for its isolated daily challenge semantics, but it does not implement V16's continuous account balance across missed days.

### 3. The existing strict strategy wrappers are Mode D / $50

The inspected `run_sniper_backtest` and `run_pullback_reclaim_backtest` wrappers force a $10 start, $50 target, $0 failure balance, 1% risk per trade, 2% daily drawdown lock, three entries per WAT day and 13:00–17:00 WAT. These are not the frozen V16 F/G/H definitions and must not be used as substitutes.

### 4. Broker execution assumptions remain provisional

`docs/BTCDANA_EXECUTION_PROFILE.md` records unresolved discrepancies between MT5's displayed zero tick size/value and the broker Rules-screen values, plus unverified execution costs and margin behavior. Its fee interpretation also means the assumed $0.15 opening fee at 0.01 lot exceeds a $0.10 risk budget on $10. No broker-valid account-level claim should be made until these assumptions are reconciled.

## Required work before the 178-day expanded replay

1. Extract and record the exact original V16 F/G/H signal rules, parameters, session construction, exit logic, and account-simulation assumptions from `SILENT_RAPID.ipynb` and its recorded outputs.
2. Port those definitions unchanged into standalone, version-controlled code. Do not substitute the newer EMA breakout or pullback/reclaim strategies.
3. Build a separate continuous-equity V16 account simulator for the $30 target. It must carry actual equity across dates, preserve the one-position rule, permit sequential trades, enforce the daily target lock, and model fees, spread, slippage, margin and stop-out explicitly.
4. Add regression tests for daily target lock, missed-day carry-forward, no reset, no overnight positions, one simultaneous position, sequential trades, and broker-cost accounting.
5. Reproduce the original 161-included-day V16 baseline exactly before adding any recovered dates.
6. Only after baseline reproduction, run the unchanged candidates on the newly validated expanded dataset. Keep the 161-day baseline and expanded result reports separate.

## Data recovery handoff

The V16.1 GitHub Actions run completed and produced artifact `silent-rapid-v161-xauusd-2024` (artifact ID `17394060657`). The artifact has been downloaded for inspection. Its detailed candle/archive audit and strategy replay are still pending; a successful workflow status alone is not a performance result.

The previously reported recovery counts (178 included, 81 missing, 3 inactive) are provisional until the downloaded audit CSV and compressed candle file can be independently checked.

## Decision

Do not start the F/G/H expanded replay yet. The exact notebook definitions and the correct continuous-equity $30 simulator are prerequisites. Do not change frozen strategy parameters or use the newer $50 wrappers to fill this gap.


## Update — 2026-12-21: source and artifact inspection completed

- Extracted the exact frozen F/G/H tuples from notebook V15.2 cell 54 and verified that V16 cell 55 asserts the copied definitions equal `C152`.
- Recorded the schedule builder, account assumptions, and execution semantics in [V16_FGH_FROZEN_SPEC_AND_ARTIFACT_AUDIT.md](V16_FGH_FROZEN_SPEC_AND_ARTIFACT_AUDIT.md).
- Downloaded and independently inspected artifact `silent-rapid-v161-xauusd-2024` (ID `17394060657`).
- Confirmed the artifact's coverage: 178 included dates, 81 missing-download dates, 3 inactive dates; 202,920 rows, exactly 1,140 rows for each included date.
- Confirmed the included CSV has no negative opening spreads; its maximum spread is about $5.95, so the original $0.80 entry filter remains necessary.
- The notebook's saved V16 baseline output is now captured in the frozen-spec report, but the baseline has not yet been independently reproduced by standalone repository code.

**Current gate:** implementation and deterministic tests for the extracted V15.1 schedule/execution/account semantics. Do not claim that the 178-day F/G/H replay is complete.


## Update — 2026-12-21: original 161-date calendar comparison

The notebook's saved excluded-date list was converted into a machine-readable calendar manifest at `data/manifests/v16_2024_legacy_161_calendar.json`. Applying it to the V16.1 178-session artifact found only 113 of the original 161 included dates. The remaining 48 original included dates are absent from the newer archive; the newer archive also contains 65 dates that were unavailable in the original run. The calendar-only replay was stopped at the 113-session count check. It did not produce a misleading partial baseline comparison.

A targeted cache-seeded recovery of the 48 original dates is running under workflow `50697208989`, with 2 workers and 7 attempts. If recovered, those quotes will be audited and combined with the 113 shared dates to build a 161-session date-matched replay. The original 161-session quote hashes remain unavailable, so even a matching aggregate result cannot establish exact quote-level parity.


## Correction: original V16 execution bars are 1,140 rows, not full-day

A closer trace of notebook cell 55 Stage 5 resolves the earlier concern about 1,440-row full-day input. The notebook reads the 00:00–23:59 raw day into `data16`, but then filters to 01:00–19:59 UTC and stores that 1,140-row window as `market16["Bars"]`. `sample16` and `run151` execute on those 1,140 session bars. The 2024 V16 replay does not use post-20:00 quotes for entry or exit. The 1,440-row raw data is used upstream for activity/continuity checks; after the session filter, the earliest sampled index is 61 (02:01), so 00:00–00:59 does not affect the selected candidate schedule.

Therefore the correct parity dataset is 161 dates × 1,140 session rows = 183,540 rows. The 178-session archive's 1140-row format is compatible. The original-calendar replay failed because only 113 of 161 dates were present, not because of the row window. The corrected pipeline combines the 113 primary dates with the 48 recovered dates, then runs the original F/G/H aggregate comparison.

A full-day BI5 decoder and loader were also added as a separate provenance/diagnostic utility, but the full-day replay workflow was disabled; it must not be used as the V16 parity runner.


## 2026-12-21 — 161-session merge pipeline

The previous date-only replay was invalid because it selected only 113 of the original 161 dates from the V16.1 178-session archive. The parity workflow has been corrected: it now merges the base 178-session dataset with the recovered original-date dataset, filters against the reconstructed original 161-date calendar, rejects conflicting duplicates and schema mismatches, and requires exactly 161 continuous 1,140-row UTC sessions. It records per-date quote hashes and merged-file checksums before replay.

The V16 replay runner now compares the six F/G/H margin-mode rows against the saved original 161-session aggregate figures: F final $4.45 / 3 trades / 0 wins; G final $3.88 / peak $59.35 / 44 trades / 10 wins; H final $2.30 / 2 trades / 0 wins; all with zero $30 target days. This is an aggregate comparison only; the original per-trade quote hashes and detailed original trade log were not preserved. Recovery attempt 2 reached 27/48 dates; 21 remain missing. A third cache-seeded retry is available through the dispatcher after the current V13 recovery finishes.
