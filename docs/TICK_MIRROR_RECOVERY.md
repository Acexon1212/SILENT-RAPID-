# XAUUSD tick-mirror recovery — scope and controls

**Status:** automated reference recovery workflow added; data replay result pending.  
**Branch:** `xauusd-demo-preparation`

## Why this fallback exists

The direct historical BI5 recovery workflow returned repeated transport failures and recovered only 15 complete BID/ASK date pairs out of 259 requested weekdays. A public mirror was identified that packages XAUUSD tick-by-tick BID/ASK data into weekly gzip CSVs. Its published data comes from the same Dukascopy public feed, so it is a delivery-path fallback, not an independent market-data source.

Sources:
- 2025 mirror: https://github.com/Touhid-HZ/xauusd-tick-data-2025
- 2026 mirror: https://github.com/Touhid-HZ/xauusd-tick-data-2026
- 2026 machine-readable coverage: https://raw.githubusercontent.com/Touhid-HZ/xauusd-tick-data-2026/main/DATA_STATUS.json

The 2026 manifest last reports quote coverage through **2026-12-04**. The V13 development calendar ends **2026-12-18**, leaving ten weekday sessions at the end of the requested range without coverage in that snapshot. The 2025 mirror is used for the final three weeks of 2025, including a prior-day quote seed for the requested 2025-12-23 start.

## Pipeline

`scripts/recover_xauusd_tick_mirror.py`:

1. Reads the public source manifests and checks that both datasets identify XAUUSD and Dukascopy provenance.
2. Downloads 2025 weeks 51–53 and all 2026 weekly files overlapping the requested range.
3. Verifies 2026 compressed byte counts against its manifest and records SHA-256 for every downloaded file.
4. Reads gzip CSVs in bounded chunks, validates ordered timestamps and positive, non-crossed BID/ASK quotes, then reconstructs one-minute BID/ASK OHLC.
5. Includes only dates with all 600 actual tick-minute buckets in the original 08:00–17:59 UTC calendar window and at least one active minute.
6. Builds full-day 1,440-row files for the V13.4 feature engine. Minutes without ticks are forward-filled from the last known quote, never from a future quote; the number of synthetic minutes is recorded.
7. Writes a daily audit and dataset manifest. It only marks the original calendar rule as matching if 245 included sessions, the three source-reported inactive dates, and the original first/last dates all match.

The replay workflow then runs the frozen candidates as a **partial-reference diagnostic**. A partial dataset can help diagnose whether the source-derived strategy port behaves plausibly, but cannot establish original notebook parity or independent out-of-sample performance.

## Important limitations

- Tick mirrors redistribute the same Dukascopy-origin feed; they do not validate broker-specific TradeWill prices or fills.
- Tick-to-M1 aggregation may differ from the original BI5 candle archive.
- Forward-filled minutes are synthetic flat bars; they are explicitly counted. The strategy engine is not allowed to treat this dataset as exact original quote parity.
- The current published 2026 cutoff leaves 2026-12-05 through 2026-12-18 unavailable. Do not silently fill these missing sessions or call a partial replay a 245-session test.
- No strategy promotion, demo order execution, or live execution is enabled by this workflow.

## Daily outcome uncertainty diagnostics

The frozen V13.4 replay now adds `DailyProfitabilityDiagnostics` to every candidate/margin report. It includes all processed sessions (including no-trade zero-profit days), daily target hit frequency, circular moving-block bootstrap 95% intervals for target frequency and mean daily net, percentiles, best/worst day, average loss day and longest losing-day streak.

Bootstrap intervals are descriptive sampling uncertainty conditional on the supplied dataset, rules and cost model. They do not correct selection bias, regime shifts, incomplete history or broker execution mismatch. Fewer than 30 sessions are explicitly labelled `INSUFFICIENT_SESSIONS`.
