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
