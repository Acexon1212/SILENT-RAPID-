# Data Provenance and Immutable Manifests

## Dataset V16.1 — 2024 XAUUSD M1 BID/ASK

- Provider/source path: Dukascopy historical BID/ASK minute candle files (BI5), recovered through GitHub Actions.
- Instrument: XAUUSD.
- Session retained: 01:00–19:59 UTC, 1,140 M1 rows per included date.
- Requested weekdays: 262.
- Included: 178 dates / 202,920 rows.
- Missing download: 81 dates.
- Inactive: 3 dates.
- First included date: 2024-01-02.
- Last included date: 2024-12-31.
- Validation: continuous one-minute timestamps per date, finite OHLC, valid OHLC ordering, non-crossed BID/ASK, non-negative opening spread.
- The 81 missing dates are unknown/unavailable, not no-trade dates.

## Immutable artifact references

Recovery workflow run: `50680461452`  
Recovery artifact ID: `17394060657`  
Recovery artifact SHA-256: `1425ab800a33f35bf0ff122cfa642be10e9189d4abe9b39d22cc8afbbf50e44d`

Inner file SHA-256:
- `xauusd_2024_m1_bid_ask_included.csv.gz`: `25a013b53fda41f6e8ebb34c799004fcd71aeb357f66077bce515bcbd1fa2278`
- `data_quality_audit.csv`: `88cc6522cbc828f900a9582e21c37f73252daeb05675062b39d37152ac1ed65e`
- `download_status.csv`: `43e571dce93a5d0f4051756130ed2837ef3d4e7a7e40f03f8c2e7531eeaf9bc4`
- `coverage_summary.csv`: `8bf708d71436b1a1a86e5116d5889961338e1b9bac54cef3c33814bbb388c84d`

Replay workflow run: `50695914298`  
Replay artifact ID: `17394317289`  
Replay artifact SHA-256: `79b305a039faeb5d50df140d40e35aeb606b162e355988c13165073c5b6f5872`

## Timestamp provenance limitation

Timestamps are UTC minute labels in the recovered historical files. Structural continuity and UTC session boundaries were checked. The repository does not currently preserve original provider response headers, retrieval timestamps for each source BI5 object, or point-in-time publication/availability evidence. Therefore historical price timestamp integrity is partially validated, but point-in-time data availability cannot yet be independently certified.

## Original V16 161-session dataset

The notebook output preserves the old 161-date included/excluded calendar and aggregate metrics, but the original quote pickle/archive and per-date quote hashes are not present in the repository. The 161-date calendar can be reconstructed from the notebook's recorded exclusion list; quote-hash and trade-by-trade historical parity remain unverified until the original files are recovered.

## V15.1 245-session development dataset

The notebook records a zero-mismatch schedule assertion against `sessions151`, but the underlying market sessions, feature tables, and exact quote hashes are runtime objects not preserved in the repository. The 245-session schedule and data provenance cannot be independently rebuilt from the notebook source alone.


## V16.1 2024 immutable manifest — generated 2026-12-21 00:00:36 UTC

- Source: Dukascopy XAUUSD daily BID and ASK M1 candle files.
- Compressed dataset: `xauusd_2024_m1_bid_ask_included.csv.gz`.
- Compressed file size: 4,713,236 bytes.
- SHA-256: `25a013b53fda41f6e8ebb34c799004fcd71aeb357f66077bce515bcbd1fa2278`.
- Rows: 202,920 across 178 sessions; each session has 1,140 consecutive one-minute rows from 01:00:00 through 19:59:00 UTC.
- First timestamp: 2024-01-02 01:00:00 UTC. Last: 2024-12-31 19:59:00 UTC.
- Coverage audit: 262 weekdays, 178 INCLUDED, 81 MISSING_DOWNLOAD, 3 INACTIVE.
- The generated manifest contains a canonical row SHA-256 for every included date and is stored as a workflow artifact; the manifest is preserved in GitHub Actions artifact `silent-rapid-v161-2024-dataset-manifest` (artifact ID `17395470521`, SHA-256 `75990205fe20b3958286be820173f34b0052aeb2c96d7c8ece363a913f091e83`). It is not yet committed as a repository file.

### Timestamp and point-in-time limitation

BI5 timestamps are seconds from midnight and are decoded into timezone-aware UTC timestamps. The 2026-12-21 value above is the retrieval/manifest-generation time, not the time the historical quotes first became available to market participants. Dukascopy does not provide a point-in-time publication timestamp in this dataset. This archive therefore cannot establish that every row was publicly available at the exact historical decision time, nor does it represent BTCDana-native executable quotes. The 2024 dataset is historical price evidence with this provenance limitation, not a point-in-time news or vendor-availability dataset.


### V13.4 source reconstruction added

- Notebook source cells 32, 36, 54, and 60–64 were inspected.
- Frozen A/B/C/D/E/CONTROL filter/method/rank definitions and causal feature formulas are documented in `docs/V13_4_FROZEN_RECONSTRUCTION_SPEC.md`.
- Pure filter and selection semantics are implemented in `src/silent_rapid/v13_candidates.py`, with unit tests in `tests/test_v13_candidates.py`.
- This is source-level rule reconstruction only. V8 feature-table, exact `setup12` affordability and `execute81` parity remain outstanding.


## V16 original 161-session recovery update — 2026-12-21

- The original notebook's 161 included dates were reconstructed from its saved exclusion list.
- Compared with the V16.1 178-session archive, 113 dates overlap; 48 original included dates were missing from that archive.
- Targeted recovery attempt 1 retrieved 11/48 dates (artifact `17395667575`). Attempt 2 reused that cache and retrieved 27/48 total; 21 remain missing (artifact `17396477907`).
- The strict 48-date gate failed as intended, so the 161-session replay did not run. Original quote hashes and trade-level parity remain unverified.
- A further retry may be performed after the independent V13.4 development-data recovery to avoid competing requests against the historical source.

## V13.4 original 245-session development calendar

Notebook V2/V5 source outputs preserve the derivation rule:
- Date range: 2025-12-23 through 2026-12-18.
- Weekdays requested: 259.
- V2 session requirement: exactly 600 one-minute rows from 08:00 through 17:59 UTC.
- Complete V2 sessions: 248.
- V5 inactive dates excluded: 2025-12-25, 2026-01-01 and 2026-04-03.
- Expected V13.4 development sessions: 245.

The original standalone 245-date list was not saved. GitHub reconstructs it from BI5 data using the source rules and checks the 248/3/245 counts and first/last dates. This is a source-rule and aggregate match, not independent exact date-list parity. In addition, all 245 included dates must have complete 1,440-row full-day BID and ASK files before V8 M5/M15 features can be built.

Recovery workflow `50701843480` is in progress. Its output will include raw-file hashes and per-date status; the calendar validation workflow will separately test session eligibility and full-day quote completeness. The V13.4 feature and replay implementations are in GitHub, but row-level V8 feature parity has not yet been established.

## V13.4 implementation provenance

- `src/silent_rapid/v13_4_features.py`: source-derived M5/M15 resampling, EMA, ATR, RSI, prior-six-bar, rejection, session and filter calculations.
- `src/silent_rapid/v13_4_replay.py`: frozen rank selection, ATR stop/3R target, affordability, execution costs, conservative stop-first handling and continuous account replay.
- `scripts/run_v13_4_candidates.py`: all 12 candidate/margin variants, filter availability, daily/trade CSVs and run manifest.
- These are tested reference implementations. Exact quote/date and per-trade parity remain unverified until the 245-session data is recovered and compared.


### Per-file retrieval metadata

The range-recovery script now records, for future downloads, per-file retrieval time, source URL, HTTP Date, Last-Modified, ETag, Content-Length, Content-Type and file SHA-256 in CSV and `.meta.json` sidecars. These headers document the transport response and file identity; they do **not** prove when the historical prices first became available to market participants. The currently running V13 recovery job `50701843480` started before this metadata enhancement, so its first artifact will not contain the new per-file header sidecars; any retry will.


### V16 recovery provenance enhancement

The V16 2024 BI5 recovery script now records per-file retrieval time, HTTP Date, Last-Modified, ETag, Content-Length, Content-Type and SHA-256 sidecars; the daily audit also includes BID/ASK raw-file hashes and a recovery manifest. The next cache-seeded V16 retry will attach this metadata to newly downloaded files. Previously cached files from attempts 1–2 have checksums but no historical HTTP headers. As above, transport headers are not proof of when the data was first available historically.
