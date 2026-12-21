# Known Limitations

1. The $30 net-every-required-day objective is an unproven and extremely demanding research hurdle, not a guaranteed or established achievable return.
2. BTCDana margin, commission, stop-out, and slippage assumptions remain partly unverified.
3. Dukascopy M1 is a proxy feed, not BTCDana-native executable quotes.
4. The 2024 recovered dataset has 81 missing weekdays and 3 inactive dates; 178 included sessions are not a complete year.
5. The original 161-session quote archive/hashes are missing. Only notebook outputs and the original date exclusions remain.
6. The original 245-session development market/feature objects and exact data manifest are missing.
7. The standalone 178-session replay does not match saved notebook 161-session trade counts; it is not parity-certified.
8. M1 OHLC cannot establish tick-level ordering when both stop and target are touched; conservative stop-first is required.
9. M1 OHLC cannot fully model queue position, spread spikes inside bars, partial fills, latency, or broker-specific stop-out sequencing.
10. Perfect-hindsight V14.1 results are oracle upper-bound analysis only.
11. V13.4 A–E/CONTROL labels do not yet provide enough formula detail for exact reconstruction.
12. The current research system is not a live execution bot and must not be described as one.


13. V13.4 strategy filter formulas and rank-selection semantics have now been extracted from notebook source, but the original V8 feature frame, 245-session quotes and exact execution constants still prevent a parity-certified independent replay.


13. V13.4 filter formulas and rank-selection semantics are now extracted and documented. The remaining blocker is not the definitions: it is the missing original V8 feature table, exact 245-session quote inputs, and parity of the execution engine.
14. The 2024 opportunity-anatomy output counts raw scheduled timestamps, not affordable account entries. H has multiple timestamps per session; these are overlapping hypothetical paths, not independent trials or sequential account trades.
15. The dataset manifest's retrieval timestamp records when the archive was built, not when the source first made the 2024 quotes available. Point-in-time vendor availability is not independently established.


16. The original V16 notebook reads full-day raw quotes but filters to 01:00–19:59 UTC before building execution bars. The parity dataset therefore requires 1,140 rows/session, not 1,440. A full-day loader exists for diagnostics only and is not the V16 parity path.
17. The first 48-date recovery attempt did not download any missing dates because the workflow script had a syntax error before the recovery loop. That artifact is empty/not accepted; the corrected bounded run is pending.


18. The original V13.4 245-date list was not preserved as a standalone manifest. The notebook preserves the date range, 248 complete 600-row session count, three inactive dates and 245 final sessions. Rebuilding the list from current BI5 quotes can match the source rules and aggregate counts, but exact date-list identity remains unverified without the original list or quote hashes.


19. The first 48-date recovery attempt retrieved only 11/48 dates. Its artifact is a partial cache seed, not a complete dataset. A strict retry now requires all 48 dates before downstream parity can run.


20. The new V13.4 feature builder is source-derived and unit-tested, but it has not yet been compared row-for-row with the original Colab `v8` feature table. Its filters and feature outputs must remain classified as reconstructed until the original 245-session data and reference outputs are recovered or the independent reference is validated.


21. The V13 calendar reconstruction distinguishes 600-row 08:00–17:59 session eligibility from the separate 1,440-row full-day quote requirement needed for V8 M5/M15 resampling. A matching session calendar without complete full-day quotes is insufficient to run the V13.4 feature engine.


22. The second original-161 recovery attempt reached 27/48 missing dates, leaving 21 unavailable. The exact V16 161-session replay remains unverified. The V13.4 development data recovery proceeds independently.


23. The controlled dispatcher currently exposes only implemented data recovery, calendar validation, frozen V13.4/V16 replay, failed-job resume and the approved validation chain. New strategy research, ML, survival, sequential-target, stress-test and report-generation actions remain pending implementation. The mobile dashboard is also pending.

24. The mobile HTML dashboard and automatic status refresher are implemented, but the repository's GitHub Pages setting is currently disabled (`has_pages=false`). A public dashboard URL cannot be claimed until Pages is enabled once and the manual deployment workflow succeeds.
