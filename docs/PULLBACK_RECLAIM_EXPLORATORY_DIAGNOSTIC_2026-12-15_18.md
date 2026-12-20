# Exploratory M5 Pullback/Reclaim Diagnostic — 2026-12-15 to 2026-12-18

**Status: RESEARCH ONLY — NOT A PROFITABILITY CLAIM**

## Why this experiment was run

The existing M15 EMA20/EMA50 + M5 20-bar breakout candidate produced eight signals in the 2026-12-15 to 2026-12-19 archive. All eight were rejected by the agreed 1% risk gate. Their estimated stop risks were approximately $4.48–$6.77 against a $0.10 budget on a $10 account.

A pullback/reclaim concept was therefore examined as a diagnostic alternative. The risk gate was not disabled in any official result; the exploratory replay below only measures signal behaviour and is explicitly non-executable.

## Data and assumptions

- Instrument: XAUUSD.
- Source: Dukascopy tick archive, not BtcDana executable quotes.
- Sample: 2026-12-15 through 2026-12-18 UTC (the archive had no Saturday 2026-12-19 ticks).
- Candles: completed Bid-based M5 and M15 OHLC.
- Session filter: 13:00–17:00 WAT.
- Context: M15 EMA20/EMA50 alignment and M5 EMA20/EMA50 alignment.
- Entry: recent M5 pullback touching the EMA20 area, followed by a same-direction close back beyond EMA20 with a candle body of at least 0.2 ATR.
- Stop: five-bar swing extreme plus a 0.1 ATR buffer.
- Target: 1.5 times initial stop distance.
- Replay: one position at a time, 250 ms entry latency, 45-minute maximum hold, executable Bid/Ask exit side.
- Cost assumptions: $100 per $1 price move per 1.00 lot (provisional), 0.01 lot, $15/lot opening fee, and $0.02 adverse slippage per side.
- No live orders. No BtcDana contract validation. No swap or margin model.

## Exploratory result

| Measure | Result |
|---|---:|
| Generated signals | 29 |
| Replayed sequential trades | 13 |
| Positive net trades | 4 |
| Negative net trades | 9 |
| Win rate | 30.8% |
| Profit factor (USD net P/L) | 1.09 |
| Net P/L at assumed 0.01 lot | +$3.78 |
| Mean net result | -0.08R |
| Median net result | -0.25R |
| Mean entry spread | $0.412 |
| Estimated initial stop-risk range | $4.77–$21.04 |

The positive dollar sum is not evidence of a repeatable edge: position risk varied substantially, the sample is tiny, and mean/median normalized R were negative. The 1% risk gate would reject all of these signals on a $10 balance under the provisional contract multiplier and fee assumptions.

## Decision

**Do not promote this candidate. Do not tune it against this same date range and then call the result out-of-sample.**

The pullback/reclaim candidate has not demonstrated positive expectancy. It also fails the current $10 / 1% risk compatibility test by a wide margin. The next experiment must use a separately reserved date range, preserve the risk controls, and report signal quality in normalized R as well as cost-adjusted P/L.

## Important limitations

This was a compact exploratory replay, not the production event-driven backtester. It used a simplified sequential tick scan and did not fully reproduce every production control (including the formal WAT day-end liquidation and daily challenge state machine). Treat the figures as a screening diagnostic only. A full reproducible implementation and independent validation are required before any candidate can be considered.

The $15/lot fee and $100-per-$1-per-lot multiplier remain provisional broker assumptions. Until BtcDana's actual fee basis, tick value, contract size, minimum volume, and margin behaviour are verified, these dollar results are not broker-valid.
