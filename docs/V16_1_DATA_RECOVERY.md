# V16.1 — 2024 XAUUSD M1 data recovery

## Purpose

V16.1 follows the V16 frozen-strategy validation. The saved notebook reports 262 requested weekdays, 161 included dates, 100 MISSING_DOWNLOAD dates, and one INACTIVE date. That coverage gap is large enough that the 2024 strategy results cannot be treated as a complete-year validation.

This GitHub implementation replaces the Colab-only downloader with a repeatable GitHub Actions job. It downloads Dukascopy XAUUSD one-minute BID and ASK candle files, validates BI5 payloads, checks the same 01:00–19:59 UTC session window, and exports a date-level audit plus joined BID/ASK data for included sessions.

## What it does — and does not do

- Uses historical market data only; it does not connect to a broker or send orders.
- Uses low download concurrency and retry/backoff to reduce HTTP 503 failures.
- Keeps every weekday in the 2024 denominator, including inactive holidays, to match V16's 262-day calendar.
- Requires 1,140 joined one-minute rows in the validation window, continuous one-minute timestamps, valid OHLC relationships, finite values, and non-negative BID/ASK spread.
- Preserves failed dates in the audit rather than silently dropping them.
- Does not alter candidates F/G/H, their parameters, account assumptions, or earlier V15/V16 notebook results.
- Does not rerun the frozen account simulation yet. The notebook's strategy runtime objects are not stored in GitHub with the notebook, so the account replay must be made self-contained and regression-tested before recovered dates are added to strategy results.

## Run it from a phone

1. Open https://github.com/Acexon1212/SILENT-RAPID-
2. Tap Actions.
3. Select V16.1 - Recover 2024 XAUUSD M1 Data.
4. Tap Run workflow.
5. Keep year 2024, workers 2, attempts 5, then run.
6. Open the completed run and download the artifact named silent-rapid-v161-xauusd-2024.

The artifact contains download_status.csv, data_quality_audit.csv, coverage_summary.csv, the joined compressed CSV for included sessions, and a ZIP containing those outputs plus downloaded BI5 source files.

The workflow retains the artifact for 30 days. GitHub-hosted runners are ephemeral, so the artifact is the persistent handoff.

## Acceptance criteria

The data-recovery stage is accepted only when the audit covers all 262 expected weekdays and reports each as INCLUDED, INACTIVE, or a clearly explained failure. A recovered date is not automatically eligible for strategy replay: it must pass all original V16 session checks.

The saved V16 baseline remains unchanged: 161 included dates, three frozen candidates, zero candidates profitable across both historical samples, and zero 2024 daily target hits. Those are historical notebook outputs and must not be overwritten by this data-only stage.

## Next engineering stage

After the artifact is inspected, port the frozen V16 session builder and account simulator into a version-controlled Python module. First reproduce the original 2024 161-date baseline exactly from the notebook's recorded assumptions. Only then run the same frozen candidates on newly recovered eligible dates. Keep baseline and recovered-data reports separate, and do not tune on the 2024 validation set.