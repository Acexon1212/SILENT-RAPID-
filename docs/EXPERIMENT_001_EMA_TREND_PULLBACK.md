# Experiment 001 — M1 EMA trend-pullback continuation

**Status: preliminary negative result; research only.**  
**Instrument:** XAU/USD  
**Data:** Dukascopy Bid/Ask ticks, 2026-12-01 through 2026-12-02 UTC  
**Venue caveat:** This is not BtcDana data and must not be called broker-validated.

## Strategy frozen for this first test

Signals are evaluated only after a completed one-minute candle:

- Trend filter: EMA(20) above EMA(50) for longs; EMA(20) below EMA(50) for shorts.
- Pullback: preceding candle's low touches/breaches EMA(20) for longs; preceding high touches/breaches EMA(20) for shorts.
- Confirmation: current completed candle closes beyond the preceding candle's high for longs, or below its low for shorts, and closes in the signal direction.
- Volatility: ATR(14) simple rolling true-range average.
- Stop: 1.2 × ATR(14).
- Target: 1.5 × ATR(14).
- Maximum holding time: 10 minutes.
- One position at a time; no overlapping trades.
- Entry only after the completed signal candle, with 250 ms assumed latency.
- No overnight positions; close at WAT day boundary.

No parameter optimization was performed. This is a baseline candidate, not a claimed profitable strategy.

## Cost and sizing assumptions

| Input | Test value | Evidence / status |
|---|---:|---|
| Volume | 0.01 lot | User-provided MT5 minimum |
| P/L multiplier | $100 per $1.00 move per 1.00 lot | Provisional Rules-page implication; conflicts with MT5 tick value display |
| Opening fee | $15 per lot once | Broker fee schedule; $0.15 at 0.01 lot |
| Round-trip commission | $0 | Avoids double-counting the opening fee |
| Spread | Actual Dukascopy Bid/Ask | Cross-venue, not BtcDana |
| Adverse slippage | $0.02 per side | Sensitivity assumption, not measured |
| Entry latency | 250 ms | Assumption, not measured |
| Swap | Not charged | Intraday-only test; no overnight holding |
| Margin | Not simulated | Contract/margin calculation still unresolved |

## Preliminary replay result

| Metric | Result |
|---|---:|
| Completed trades | 23 |
| Winning trades | 8 |
| Losing trades | 15 |
| Trade win rate | 34.8% |
| Take-profit exits | 8 |
| Stop-loss exits | 14 |
| Time exits | 1 |
| Mean net P/L per completed trade | -$0.81 |
| Sum of trade net P/L before challenge balance floor | -$18.53 |

The challenge ledger floors a loss at the remaining account balance, so the sum of raw trade P/L is not identical to the balance change after a challenge reaches $0.

### Daily challenge outcomes (WAT, UTC+1)

| WAT date | Trades | Ending balance | Outcome |
|---|---:|---:|---|
| 2026-12-01 | 10 | $0.00 | FAILED |
| 2026-12-02 | 10 | $0.00 | FAILED |
| 2026-12-03 | 3 | $14.35 | UNRESOLVED |

The third WAT date contains only the final partial hour of the UTC dataset. It is not a full trading day and must not be compared as a complete challenge day.

## Interpretation

This first configuration **failed** the $10-to-$50 challenge on both complete WAT days. It is not a candidate for deployment or live use. The result is useful because it gives us a concrete baseline to diagnose rather than an optimistic parameter search.

Important limitations:

1. The data covers only two UTC calendar dates and splits into two complete WAT days plus a partial third day. This is far too small a sample to establish an edge.
2. Dukascopy quotes are not BtcDana quotes. Spread and fills may differ materially.
3. The BtcDana MT5 tick-size/tick-value discrepancy remains unresolved. Account-currency P/L conversion is provisional.
4. Slippage and latency were assumed, not calibrated from broker fills.
5. Margin and the broker's 2× margin windows were not simulated.
6. The result does not establish that all EMA pullback strategies fail; it rejects only this exact first configuration on this short sample.

## Next experiment

Keep this configuration frozen as the baseline. Next, acquire a longer chronological XAU/USD Bid/Ask dataset and compare a small predeclared set of alternatives on a training segment, then freeze the best candidate and evaluate it on a separate later holdout. Do not tune on the holdout. Prefer BtcDana MT5 ticks once available, and keep all cross-venue results labelled as provisional.
