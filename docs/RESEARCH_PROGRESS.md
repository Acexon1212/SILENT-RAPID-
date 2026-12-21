# SILENT RAPID — Research Progress

**Last reviewed:** 2026-12-21  
**Current gate:** historical replay parity and data provenance.

## Confirmed repository state

- Latest CI run: 50696031544 — success; tests, compile, and Ruff completed.
- V16.1 recovery artifact: run 50680461452, artifact 17394060657.
- Recovery artifact SHA-256: `1425ab800a33f35bf0ff122cfa642be10e9189d4abe9b39d22cc8afbbf50e44d`.
- Included 2024 sessions: 178; M1 rows: 202,920; 1,140 rows/session.
- Coverage denominator: 262 weekdays; 81 missing downloads; 3 inactive.
- V16 replay artifact: run 50695914298, artifact 17394317289.
- Replay artifact SHA-256: `79b305a039faeb5d50df140d40e35aeb606b162e355988c13165073c5b6f5872`.

## Important validation status

The 178-session replay exists and must be preserved, but it is not exact notebook parity. The saved notebook V16 baseline on 161 dates reports F: 3 trades/final $4.45; G: 44 trades/final $3.88/peak $59.35; H: 2 trades/final $2.30. The current standalone 178-session run produced different trade counts and balances. This is a parity warning, not evidence that the extra 17 sessions explain the differences.

The notebook contains the original 161-date exclusion list and a V16 schedule-reconstruction assertion against 245 prior sessions. However, the original 161-session quote archive and the original 245-session market/feature objects are not currently preserved as repository files or recoverable GitHub Actions artifacts. A date-subset replay using newly recovered quotes can test engine behavior, but cannot establish original quote-hash parity.

## Current result classification

- V14.1 oracle: perfect hindsight; not predictive.
- V15.1 candidates and V15.2 F/G/H: historically selected development candidates.
- 2024 V16: examined historical validation year, incomplete coverage; not untouched.
- 178-session standalone replay: independent implementation output; parity unverified.
- Forward demo: not established.

## Next actions

1. Add immutable manifest/checksum record for the recovered dataset and replay artifact.
2. Re-run the original 161-date calendar subset using the current quotes and compare every metric/trade to notebook outputs; record quote-level parity as unavailable.
3. Audit the standalone execution engine against notebook `execute81` and `run151`, correcting discrepancies before accepting replay metrics.
4. Recover the 245-session original schedule inputs; if unavailable, freeze an independent new reference and label it accordingly.
5. Only then reconstruct A–E/CONTROL and launch broader experiments.


## 2026-12-21 — original 161-date calendar recovery

- Reconstructed the original 161 included dates from the V16 notebook's saved exclusion list.
- Compared that calendar with the current 178-session V16.1 archive: only 113 dates overlap; 48 original included dates are missing from the newer archive; 65 dates in the newer archive were not included in the original calendar.
- The date-only 161 replay was deliberately stopped when the runner found 113 rather than 161 sessions. No mismatched-sample performance comparison was published.
- Targeted recovery workflow run `50697208989` is recovering only those 48 missing dates, seeded from the prior BI5 cache, with 2 workers and 7 attempts. Its artifact must be audited before use.
- Latest tests after the targeted recovery change: run `50697199746` — success.


## 2026-12-21 — V13.4 source reconstruction audit

- Inspected original notebook cells 48A, 48B and 49A.
- Recovered the exact frozen A–E/CONTROL filter definitions, SELL signal universe, filter formulas, and the distinct ORIGINAL_THIRD vs FILTERED_THIRD counting rules.
- Added `docs/V13_4_RECONSTRUCTION_SPEC.md` with source-derived formulas, execution assumptions, required parity gates and prohibited shortcuts.
- No V13.4 P/L replay has been run. Exact V8 feature aggregation/reset, source dataset, and cost/stop-out parity are still required. This is intentionally not approximated.
- Source audit commit: `dc2bf57e61604a5219f8e692b44c5c98b0713e97`.


## 2026-12-21 — immutable dataset manifest and V13.4 recovery

- Successfully generated immutable manifest artifact in workflow `50697893790`.
- Artifact: `silent-rapid-v161-2024-dataset-manifest`, ID `17395111188`, SHA-256 `0c0a70fc2b0bd767571e1fe0edb622845401b1f378237c3db1dbb02f238fd617`.
- Manifest records 178 sessions / 202,920 M1 rows; dataset SHA-256 `25a013b53fda41f6e8ebb34c799004fcd71aeb357f66077bce515bcbd1fa2278`; first timestamp 2024-01-02 01:00 UTC, last 2024-12-31 19:59 UTC. Each included session has 1,140 rows.
- Provenance caveat remains: Dukascopy is a proxy feed, not BTCDana-native executable quotes; retrieval now does not prove point-in-time availability in 2024.
- Latest manifest workflow `50697931505` was a duplicate run still in progress at last check; successful immutable artifact already exists from `50697893790`.
- Recovered exact V13.4 candidate tuples and causal filter formulas from notebook cells 48A, 48B and 49A. Committed `docs/V13_4_FROZEN_CANDIDATES.md`. The original V8 feature pickle and its causal indicator/signal pipeline remain required before valid V13.4 parity.


## 2026-12-21 — immutable dataset manifest and V13.4 reconstruction

- Dataset manifest workflow `50697931505` completed successfully.
- Compressed 178-session dataset SHA-256: `25a013b53fda41f6e8ebb34c799004fcd71aeb357f66077bce515bcbd1fa2278`; 202,920 rows, 178 × 1,140-row sessions.
- Per-session canonical hashes generated; manifest artifact `17395470521`. Workflow is being updated to commit the manifest into `data/manifests/` so the hashes are versioned with the code.
- Recovered V13.4 candidate definitions and the causal M5/M15 resampling, ATR/RSI/EMA, M15 rejection and filter semantics from the original notebook. Full specification: `docs/V13_4_FROZEN_CANDIDATE_SPEC.md`.
- The V13.4 245-session quote/feature input remains missing. Definitions are documented; no 2024 candidate run has been started.
- The targeted 48-date original V16 recovery run `50697208989` remains in progress; no recovered quote output has been audited yet.


## 2026-12-21 — V13.4 reusable selection primitives

- Added `src/silent_rapid/v13_candidates.py` with the six frozen candidate definitions, source-derived causal filter calculations, and explicit ORIGINAL_THIRD/FILTERED_THIRD selection semantics.
- Added unit tests for frozen definitions, filter formulas, invalid/unaffordable setup handling, and the key distinction between the two ranking methods.
- GitHub Actions run `50698158768`: compile, all unit tests and Ruff completed successfully.
- This is a tested rules component only. No historical V13.4 strategy result is claimed until the original V8 feature series and V13.1 execution are reconstructed and parity checked.


## 2026-12-21 — V16 opportunity anatomy and V13.4 source recovery

- V16 causal opportunity anatomy completed on the 178-session examined 2024 dataset. Workflow `50698193047` succeeded; artifact `17395031906`.
- First threshold outcomes: F 1/178 TP-first, 158/178 SL-or-gap-first; G 27/178 TP-first, 149/178 SL-or-gap-first; H 76/3,191 TP-first, 2,335/3,191 SL-or-gap-first. H timestamps overlap and are not independent trials.
- Median MFE was below median MAE for all three candidates. This is forward-label research only; it does not model account affordability, margin, or survival.
- Reconstructed V13.4 candidate rules from notebook cells 32, 36, 45, and 60–64. Canonical implementation is `src/silent_rapid/v13_candidates.py` with `tests/test_v13_candidates.py`; duplicate experimental files were removed.
- V13.4 is not replay-ready: the original V8 feature table and exact 245-session data remain unavailable. The source-level rules are preserved, but no new backtest result is claimed.
- Immutable V16.1 manifest generated successfully in workflow `50697931505`; artifact `17395470521`, SHA-256 `75990205fe20b3958286be820173f34b0052aeb2c96d7c8ece363a913f091e83`.
- Targeted recovery of 48 original V16 dates remains running in workflow `50697208989`; no recovered artifact has been published yet.


## 2026-12-21 — causal opportunity anatomy completed

- Patched the analysis to separate MFE/MAE through first modeled exit from excursions over the rest of the session; these are distinct forward labels.
- Workflow `50698276188` completed successfully; artifact `17394982374`. Report committed at `docs/V16_OPPORTUNITY_ANATOMY_2024.md`.
- F: 178 raw schedule opportunities; 1 TP-first, 158 SL-or-gap-first, 19 session-close. Median MFE/MAE through first exit: $0.648 / $1.757; median time to first outcome 5 minutes.
- G: 178 opportunities; 27 TP-first, 149 SL-or-gap-first, 2 session-close. Median MFE/MAE: $1.940 / $3.648; median time 165 minutes.
- H: 3,191 raw scheduled timestamps; 76 TP-first, 2,335 SL-or-gap-first, 780 session-close. Median MFE/MAE: $1.880 / $3.640; median time 74 minutes. H timestamps overlap within dates and are not independent account trades.
- This is a schedule-level market-path study, not account replay: no affordability, margin, stop-out, sequential overlap, or continuous balance is modeled. It is not proof of predictive edge.
- Latest CI after V13.4 selection compatibility and opportunity-test lint fixes: workflow `50698300008` — success (81 tests; Ruff clean).
- Original 48-date recovery `50697208989` remains in progress at the historical-download step. The second same-group run `50697218489` is pending; no recovery artifact has been accepted.


## 2026-12-21 — corrected V16 parity window and recovery retry

- Re-read the complete notebook cell 55 Stage 5 and confirmed the original V16 execution session object stores only 1,140 bars (01:00–19:59 UTC). The 1,440-row full-day input is filtered before `sample16` and `run151`; no post-20:00 quotes are used in V16 execution.
- Correct parity target: 161 × 1,140 = 183,540 rows. The previous full-day concern was corrected; the full-day utility is retained only as a separate data/provenance tool.
- The first targeted 48-date recovery attempt failed immediately due a malformed newline in the new timeout argument assignment; no data artifact was accepted. The script syntax was corrected.
- Recovery workflow now uses 4 workers, 3 attempts, 5-second connect and 12-second read timeouts, with concurrency cancellation enabled to avoid duplicate long-running attempts. Corrected run `50699350693` is pending.
- The new session parity workflow will combine the 178-session primary archive with the targeted 48-date CSV and validate all 161 original dates before replay.


## 2026-12-21 — original V13 245-session calendar recovery prepared

- Notebook V5 cell 20 output confirms 248 complete 08:00–17:59 UTC sessions, 600 candles/session, with three inactive dates excluded: 2025-12-25, 2026-01-01 and 2026-04-03. Final active development sample: 245 sessions, first 2025-12-23 and last 2026-12-18.
- Source-derived calendar specification committed at `data/manifests/v13_245_development_calendar_spec.json`.
- Exact standalone 245-date list was not preserved in the notebook or repository. The recovery will rebuild it from BI5 data using the original 600-row session and inactive-date rules. Matching 248/3/245 counts and endpoints is a rule-and-aggregate match, not independent exact date-list parity.
- Added a bounded 259-weekday raw BI5 recovery workflow (4 workers, 3 attempts, 5s connect / 12s read timeout) that will start after V16 161-session parity completes.
- A second workflow will classify the original 245 calendar and build a full-day 245-session quote archive only if the recovered data matches the source rules. Otherwise it preserves the audit and marks parity unverified.


## 2026-12-21 — 48-date recovery retry

- First bounded recovery workflow `50699454036` completed at workflow level but recovered only 11/48 original dates; 37 remained unavailable after HTTP 503/timeouts. Its artifact `17395667575` is retained as the cache seed for retry.
- The first 161-session parity workflow `50700017605` failed during date combination because 37 original dates were still missing. No F/G/H replay was run on a partial 113+11 dataset.
- The recovery job now seeds from artifact `17395667575`, uses 2 workers, up to 5 attempts, 5-second connect and 15-second read timeouts, and requires exactly 48 included dates before it can finish successfully.
- Corrected retry run `50700334207` is in progress. The downstream 161-session parity workflow runs only after a successful complete recovery.


## 2026-12-21 — V13.4 causal feature pipeline implemented

- Added `src/silent_rapid/v13_4_features.py` with per-day M5/M15 resampling, EMA9/20/50, Wilder ATR14/RSI14, prior-six M15 highs/lows, wick/range features, closed-bar alignment and the V13.4 rejection/filter flags A–E/CONTROL.
- The feature builder retains the full 1,440 M1 rows for causal timeframe resampling, then returns the original 1,140 decision rows from 01:00–19:59 UTC. M5/M15 bar timestamps are checked not to exceed the decision timestamp.
- Added tests for no-future alignment, prior-six-bar calculation, session boundaries and candidate filter combinations.
- CI run `50700610098`: 97 tests passed; Ruff passed. Latest boolean-assertion cleanup run `50700666791` is queued.
- This is a source-derived feature implementation, not a completed V13.4 account replay. The exact original 245-date list and quote hashes are not preserved; the 245-session raw data recovery workflow will run after the V16 recovery attempt completes.


## 2026-12-21 — V13.4 frozen replay engine implemented

- Added `src/silent_rapid/v13_4_replay.py` implementing the source-defined one-trade-per-day engine, SELL-only M15 rejection signals, ATR14×1 stop, 3R target, rank-3 ORIGINAL_THIRD/FILTERED_THIRD selection, affordability checks, $30 net cap and continuous account balance.
- Added all six frozen candidates A–E and CONTROL, both margin models, and the 12 saved notebook aggregate baselines from V13.4 cell 64. Baseline comparison includes final/peak balance, trades, wins/losses, target days, failure state and first trade date/net result.
- Added `scripts/run_v13_4_candidates.py` to load the recovered full-day quote archive, build causal features, run all 12 variants and export summary, daily, trade and manifest files.
- Added a downstream GitHub Actions workflow that will run the frozen candidates only when the recovered 245-session calendar passes its source-rule/aggregate checks. The report explicitly labels aggregate-only comparison; it will not claim exact quote/date parity.
- CI run `50701257025`: 103 tests passed; Ruff passed. Run `50701287977` completed all steps successfully.


## 2026-12-21 — V13 calendar completeness gates clarified

The V13 calendar audit now separates two different requirements:
1. Original V2/V5 date selection: 600 valid 08:00–17:59 UTC rows and a nonzero active-minute count, yielding 248 complete sessions minus the three recorded inactive dates.
2. V13.4 feature data: all 245 included dates must additionally have complete 1,440-row full-day BID and ASK files.

The calendar builder now accepts valid partial BI5 payloads when checking the 600-row session rule, records full-day completeness separately, and prevents full-day dataset construction unless every included date has all 1,440 rows on both sides. This avoids incorrectly excluding a valid V2 session merely because quotes outside 08:00–17:59 are unavailable.


## 2026-12-21 — second 161-date recovery attempt

- Strict retry run `50700334207` recovered 27/48 original dates, improving on the first attempt's 11/48. The remaining 21 dates are: 2024-02-14, 2024-05-22, 2024-06-05, 2024-06-06, 2024-07-04, 2024-07-05, 2024-07-08, 2024-07-16, 2024-07-17, 2024-07-18, 2024-07-19, 2024-07-22, 2024-07-23, 2024-07-24, 2024-07-25, 2024-07-26, 2024-07-29, 2024-08-07, 2024-08-22, 2024-08-23 and 2024-08-27.
- The strict 48-date requirement correctly marked the workflow failed and prevented the 161-session parity replay from running. Artifact `17396477907` contains the expanded cache and is retained for a later retry.
- The independent V13 raw quote recovery workflow `50701843480` is queued and is allowed to proceed despite the incomplete V16 parity attempt.


## 2026-12-21 — latest verification

- Added a synthetic closed-M15 SELL rejection test that checks the six-bar sweep/reclaim, upper-wick threshold, bearish candle, tradability and bar-close alignment.
- Added immutable V13.4 account-rule validation: $10 start, $30 net daily target, 0.01 lot / 1 oz exposure, 1:500 leverage, $4.57 fixed-margin diagnostic, costs, spread cap and 50% stop-out cannot be changed through the replay API.
- CI run `50702612344`: 114 tests passed; Ruff passed.


## 2026-12-21 — controlled research dispatcher

Added `.github/workflows/research-dispatcher.yml`. From GitHub Actions on mobile it can dispatch V13 raw recovery, V13 calendar validation, frozen V13.4 replay, V16 2024 replay, V16 missing-date recovery, rerun failed jobs, or start the current approved validation chain. The chained pipeline requires an explicit approval toggle and uses bounded downstream workflow timeouts.

The full requested dispatcher catalogue is not yet complete: general strategy sweeps, ML training, account-survival research, sequential daily-target research, execution stress tests and consolidated report generation will be added only when their dedicated implementations and validation gates exist. The dispatcher does not pretend those tasks are available.


## 2026-12-21 — V16 161-session merge pipeline corrected

The parity workflow now downloads both source artifacts: the V16.1 178-session archive and the V16.2 recovered original-date archive. A strict merge script reconstructs the notebook's 161 included dates, validates 1,140 continuous UTC M1 rows per date, detects conflicting duplicate quotes, hashes every date and the merged dataset, and refuses to publish an incomplete merged dataset. The replay runner now compares F/G/H aggregate outputs against the saved original 161-session notebook figures. This remains aggregate parity only; original quote hashes and trade-level baseline files were not preserved.

The V13 and V16 recovery workflows now preserve raw cache files on failure/timeout and accept a prior run ID for cache-seeded resumption. The dispatcher exposes the 161-session parity replay and both cache-resume inputs.

## 2026-12-21 — V16 161-date merge and cache-resume tests

- Added a strict two-source merge for the V16.1 base archive and V16.2 recovered original dates. It filters to the notebook's 161-date calendar, rejects gaps/conflicting duplicates, verifies 1,140 consecutive UTC minute bars per date, and records per-date and full-file SHA-256 hashes.
- Added original V16 F/G/H saved-aggregate comparison to the replay runner; it compares final balance, trades, wins/losses, target days and G's saved peak. Exact original trade-level parity remains impossible without the original quote hashes and trade log.
- Recovery workflows now preserve raw caches even on failure/timeout and accept seed run IDs for resumable recovery. The dispatcher includes the 161-date parity replay.
- CI run `50703805191`: 114 tests passed; Ruff passed.


## 2026-12-21 — mobile dashboard scaffold

Added a responsive static dashboard at `dashboard/index.html` with a verified status snapshot, V16.1 result table, V13.4 source-baseline summary, pipeline state and workflow links. Added an automatic status refresh workflow that updates `dashboard/status.json` after research workflows complete, plus a manual GitHub Pages deployment workflow. Repository metadata currently reports `has_pages=false`; the dashboard is built but not publicly deployed. One-time setup required: repository Settings → Pages → Build and deployment → Source: GitHub Actions, then run `Deploy SILENT RAPID mobile dashboard`.


Latest CI verification after V16 provenance enhancements: run `50704728735` — 114 tests passed; Ruff passed.

## 2026-12-21 — profitability gate and recovery audit

- Added `docs/PROFITABILITY_GATE_2026-12-21.md` with the saved V13.4 245-session development aggregates, the V16 F/G/H opportunity diagnostic, current data-recovery evidence, and explicit promotion criteria.
- The source-reported V13.4 results show that all 12 candidate/margin variants achieved the $30 net daily target on only 0–2 of 245 sessions. These are development reference outputs, not independently reproduced GitHub replays or out-of-sample proof.
- Audited V13 raw recovery workflow `50701843480`: only 15 complete BID/ASK date pairs from 259 requested weekdays. Calendar validation `50706546917` reports 15 included sessions versus 245 expected and `calendar_rule_match=false`.
- Frozen candidate workflow `50706585967` produced a blocked-status artifact; no V13.4 account replay was executed. A successful workflow status must not be misreported as successful data recovery or strategy validation.
- Latest XAUUSD MQL5 monitor compile `50734181224` completed with 0 errors and 0 warnings. The file remains a read-only signal monitor, not an order-executing EA.
- Decision: no candidate promoted; profitability unproven; historical data parity remains blocked. Next work must focus on auditable data recovery and a cost-aware, chronological strategy research engine—not additional execution infrastructure.

## 2026-12-21 — daily uncertainty metrics and tick-mirror fallback

- Added `src/silent_rapid/profitability_diagnostics.py`: daily target hit frequency and mean daily net with circular moving-block bootstrap 95% intervals, percentiles, best/worst day, average loss day and longest losing-day streak. No-trade days remain in the denominator. Samples under 30 sessions are labelled insufficient.
- Integrated the diagnostics into each V13.4 candidate/margin report as `DailyProfitabilityDiagnostics`.
- Added tests in `tests/test_profitability_diagnostics.py`. CI run `50735124582` passed after fixing the default block length for short samples. Earlier runs failed because the initial default block length exceeded the one-session unit-test fixture; this is corrected.
- Identified public weekly XAUUSD tick mirrors for 2025 and 2026. The 2026 mirror's machine-readable manifest currently ends at 2026-12-04, while the V13 development calendar ends 2026-12-18. The mirror has the same Dukascopy-origin data provenance, so it is a recovery path, not an independent vendor.
- Added `scripts/recover_xauusd_tick_mirror.py` and workflow `xauusd-tick-mirror-recovery.yml`. It downloads 2025 weeks 51–53 and available 2026 weeks, verifies source metadata/2026 file sizes, reconstructs M1 BID/ASK OHLC, records synthetic forward-filled minutes and daily completeness, and runs frozen candidates only as a partial-reference diagnostic.
- Added `docs/TICK_MIRROR_RECOVERY.md` documenting the pipeline and its limitations.
- Pending: the large tick-mirror recovery workflow is queued/running. Until its artifact is audited, no dataset coverage, candidate outcome, or new profitability claim is asserted.

## 2026-12-21 — risk-budget feasibility and stricter uncertainty reporting

- Added per-candidate V13.4 diagnostics for median/maximum planned risk as a percentage of current balance, trades above the 1% reference budget, and overall 1% compliance.
- The frozen V13.4 assumptions imply $0.35 round-trip cost at 1 oz exposure against a $10 starting balance. The 1% budget is $0.10, so cost alone is 3.5% of starting equity. The cost-only minimum starting balance for 1% is $35; maximum exposure at $10 under the same linear cost assumption is 0.28571 oz. This is a model arithmetic result, not a verified TradeWill quote.
- Added a Wilson score reference interval for daily-target frequency because moving-block bootstrap intervals collapse to [0, 0] when no target hits are observed. The Wilson interval is explicitly labelled as an independent-session reference; the moving-block interval remains alongside it to reflect local dependence.
- Hardened replay-manifest JSON serialization: non-finite diagnostic values are converted to JSON null rather than causing the final manifest write to fail.
- Added regression tests for cost-floor arithmetic, risk-budget reporting, rare-event uncertainty and strict JSON serialization. Latest PR test check on head commit `42b343f2fe6de47c67397fe33a63684b26ee19a2` passed (run `50735900516`).
- Earlier mirror run `50735096896` recovered a dataset artifact but failed while serializing the replay manifest because of a NaN. Its candidate outputs are not accepted: the first version also had a filtered-timestamp alignment defect, which has been corrected and covered by `tests/test_tick_mirror_recovery.py`.
- Current corrected mirror recovery/reference replay is running as workflow `50735886005`. No results from that corrected run are asserted until its dataset manifest and replay artifact are inspected.

## 2026-12-21 — December tail BI5 recovery succeeded

- Targeted direct BI5 retry workflow `50736114438` recovered **10/10** requested weekday BID/ASK pairs for 2026-12-07 through 2026-12-18. Each side decoded to 1,440 minute records; all ten dates have 600 active 08:00–17:59 UTC session minutes.
- Recovery artifact `17410691009` contains all 20 validated BI5 files, sidecar HTTP metadata and SHA-256 hashes.
- The original 245-session calendar summary is now in conflict with the available recovered dates: the mirror audit previously found 242 complete active sessions through 2026-12-04, while the tail BI5 archive adds ten more complete active sessions. This would produce 252 active sessions, before the three known inactive dates, not the source-reported 245 included sessions.
- Do not discard seven dates to force the original count. Preserve the recovered date list, compare it against the source-derived calendar rules, and label any combined 252-session replay as a new reference dataset unless exact original date-list provenance is recovered.
- The corrected mirror recovery/replay workflow `50735886005` is still running. It must be inspected before its mirror session count or candidate results are accepted.
