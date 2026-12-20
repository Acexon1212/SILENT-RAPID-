# XAU/USD tick dataset audit — 2026-12-01 to 2026-12-02

## Provenance

- Source: Dukascopy, downloaded with dukascopy-node 1.52.0.
- Instrument: XAU/USD.
- Requested range: 2026-12-01 through 2026-12-02 UTC, inclusive.
- Normalized artifact: `xauusd_ticks.csv`.
- Raw export retained separately in the workflow artifact.
- `execution_feed_match=false`: this is not the intended broker's quote stream and must not be described as broker-executable.
- Dukascopy available-size fields are not traded volume. The normalized `last`, `volume`, and `flags` fields are zero by design.

## Integrity results

| Check | Result |
|---|---:|
| Tick rows | 1,039,231 |
| First quote | 2026-12-01 00:00:00.150 UTC |
| Last quote | 2026-12-02 23:59:59.955 UTC |
| Missing fields | 0 |
| Non-finite or non-positive Bid/Ask | 0 |
| Crossed or locked quotes | 0 |
| Out-of-order timestamps | 0 |
| Repeated adjacent millisecond timestamps | 0 |
| Non-zero normalized flags | 0 |

The sequence is chronologically non-decreasing and all observed Bid/Ask quotes are positive with Ask greater than Bid.

## Spread profile

Spread is Ask minus Bid, in XAU/USD price units.

| Statistic | Spread |
|---|---:|
| Minimum | 0.001 |
| Median | 0.433 |
| 75th percentile | 0.497 |
| 90th percentile | 0.550 |
| 95th percentile | 0.590 |
| 99th percentile | 0.660 |
| Maximum | 10.814 |

- 233,519 ticks (about 22.47%) have spread above 0.50.
- 1,774 ticks have spread above 0.75.
- 476 ticks have spread above 1.00.
- 6 ticks have spread above 2.00.
- 1 tick has spread above 5.00.
- The maximum spread occurs at 2026-12-02 23:00:00.539 UTC, immediately after the observed daily closure. It must remain visible as a stress observation; do not silently delete it. A strategy gate may refuse new entries while spread is elevated.

## Time gaps

- Median inter-tick interval: 101 ms.
- 95th percentile inter-tick interval: 555 ms.
- 17,408 intervals exceed 1 second.
- 118 intervals exceed 5 seconds.
- Two intervals exceed 30 seconds; both are approximately one-hour gaps around the daily market closure (near 22:00–23:00 UTC).
- Largest interval: 3,601,242 ms.
- Additional short gaps exist during active hours. Replay must process observed quotes only and must not forward-fill prices or invent ticks.

## Assessment

**Suitable for:** initial feed-integrity checks, spread/quote behavior research, and testing the replay engine's handling of real timestamped Bid/Ask observations.

**Not sufficient for:** a profitability claim, a broker-specific execution claim, or a statistically meaningful estimate of daily $10-to-$50 challenge outcomes. It covers only two UTC dates, comes from a different venue/feed, and has no verified broker contract value, commission, or slippage calibration.

## Required before a valid strategy replay

1. Obtain the intended broker's own MT5 Bid/Ask tick export for the same symbol, or explicitly keep Dukascopy results labelled as cross-venue research only.
2. Verify the broker's exact symbol, contract size, tick value / account-currency value per price unit per lot, minimum lot and volume step.
3. Supply a frozen, pre-defined strategy instruction set. The current replay runner consumes a signal CSV; it does not generate strategy signals.
4. Calibrate commission, adverse slippage, and latency from the intended execution venue.
5. Expand the chronological sample and reserve a later unseen holdout. Do not tune on the holdout.

No strategy trades or challenge outcomes were generated from this dataset during this audit.
