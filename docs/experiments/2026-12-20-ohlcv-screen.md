# SILENT RAPID — OHLCV strategy screening (2026-12-20)

## Decision

**No strategy promoted.** All 1,116 parameter combinations tested in this screening had negative aggregate P/L on the untouched holdout segment. None reached the $50 daily target. This is a rejection of these tested configurations, not proof that every possible strategy fails.

## Challenge rules used

- Each Nigeria-time trading day starts with $10.
- A day is a WIN only if balance reaches $50.
- A day is a FAIL only if balance reaches $0.
- Otherwise the day ends unresolved and the next day resets to $10.
- Trading stops for that day after WIN or FAIL.

## Data and split

- Source: getdata-finance XAUUSD 1-minute OHLCV sample, public GitHub CSV.
- Rows read: 179,662.
- Observed coverage in the downloaded file: 2026-03-26 through 2026-09-25.
- Chronological split: first 80% for training (143,669 bars after indicator warm-up); final 20% for holdout (35,933 bars).
- Daily accounting: UTC+1 (Nigeria time).
- This is **OHLCV**, not broker Bid/Ask tick data. Volume is tick volume. It cannot establish actual spread, queue position, slippage, or intrabar price sequence.

## Execution assumptions

- Fixed 0.01 lot.
- Approximate conversion: $0.20 gross P/L per $1.00 XAUUSD price movement at 0.01 lot (assuming 20 oz per lot).
- Flat estimated round-trip cost: $0.214 per trade at 0.01 lot.
- Entry: next 1-minute bar open after a signal from the prior completed bar.
- If both stop and target are touched in one bar, stop is assumed first (conservative).
- One open position at a time; positions are closed at the Nigeria-time day boundary.
- These are screening assumptions, **not verified broker specifications**. The OHLCV test is not a substitute for the tick replay engine.

## Strategy families and parameter sweep

| Family | Combinations | Main tested logic |
|---|---:|---|
| Donchian breakout | 144 | 20-bar channel breakout, EMA20/EMA50 direction, tick-volume threshold, ATR stop/target and holding-time variants |
| Bollinger/RSI fade | 729 | 20-bar standard-deviation stretch, RSI confirmation, ATR stop/target and holding-time variants |
| RSI reversal candle | 243 | RSI extreme plus candle-direction confirmation, ATR stop/target and holding-time variants |
| **Total** | **1,116** | |

## Best holdout configuration in each family

The "best holdout" row is the least-negative holdout result within that family, not a profitable strategy.

| Family | Best parameters | Training net P/L | Holdout net P/L | Holdout average daily ending balance | Holdout WIN / FAIL days |
|---|---|---:|---:|---:|---:|
| Donchian breakout | SL 0.8 ATR, TP 2.5 ATR, volume > 1.6x average, 3-bar max hold | -$321.15 | -$67.03 | $7.91 | 0 / 0 |
| Bollinger/RSI fade | z-score 2.5, RSI 25/75, SL 0.8 ATR, TP 1.6 ATR, 5-bar max hold | -$541.87 | -$123.90 | $6.16 | 0 / 5 |
| RSI reversal candle | RSI 20/80, SL 1.2 ATR, TP 2.0 ATR, 8-bar max hold | -$10.58 | -$8.74 | $9.73 | 0 / 0 |

The strongest training-only RSI configuration made just +$0.18 across the training days, then lost -$12.97 on holdout. It is rejected as overfit / non-generalizing.

## Screening result

- Positive holdout configurations: **0 / 1,116**.
- Configurations positive on both training and holdout: **0 / 1,116**.
- Daily $50 wins: **0** in the reported best-holdout configurations.
- Some Bollinger fade variants exhausted the $10 daily balance; the best-holdout variant itself recorded five $0 failure days in holdout.
- No live or demo execution is authorized by these results.

## Next research direction

Do not keep optimizing these same parameter grids against the holdout. Preserve the holdout as used. The next meaningful experiment should use a fresh later period or broker-specific Bid/Ask ticks and evaluate a materially different entry hypothesis. Before any tick-based promotion, verify the broker's XAUUSD contract size, minimum volume/step, commission, spread distribution, and execution rules.


## Second screening cycle: Supertrend flip scalper

A separate 144-configuration sweep tested Supertrend direction flips with ATR stops/targets, holding-time limits, and an optional tick-volume filter. It used the same chronological train/holdout split and the same $0.214 estimated round-trip cost.

- Positive holdout configurations: **0 / 144**.
- Positive on both training and holdout: **0 / 144**.
- Best holdout configuration: Supertrend period 10, multiplier 4, SL 1.5 ATR, TP 2 ATR, 10-bar max hold, volume above 1.3x average.
- That configuration produced training net P/L **-$206.13** and holdout net P/L **-$36.00** across the daily-reset challenge.
- Holdout average daily ending balance: **$8.88**; daily $50 wins: **0**; daily $0 failures: **0**.

This family is also rejected. It does not justify further tuning on this already-used holdout.


## Third screening cycle: independent Dukascopy Bid/Ask M1 sample

To reduce dependence on the earlier mid-price OHLCV sample, a second public dataset was screened: Dukascopy-derived XAUUSD one-minute bid and ask OHLC files, matched by timestamp. The available sample used here covers 2026-01-01 through 2026-10-19.

- Matched bars: **373,042**.
- Chronological split: 2026-01-01 to 2026-08-01 training (204 Nigeria-time trading days); 2026-08-02 to 2026-10-19 holdout (68 days).
- Median minute-open spread: **$0.77** in training and **$0.63** in holdout; overall 95th percentile: **$3.71**. This is a strong warning that spread conditions vary materially.
- Entries used Ask open for BUY and Bid open for SELL; exits used Bid-side OHLC for BUY and Ask-side OHLC for SELL. A stop was assumed first if both stop and target were touched in one minute.
- Commission assumption: $0.15 round trip per 0.01 lot; adverse slippage assumption: $0.02 per side. These are still estimates, not verified SILENT RAPID broker settings.
- No separate fixed spread charge was added because the bid/ask sides were used directly.

Three previously selected candidate configurations were replayed unchanged, then entry-spread thresholds were selected using training results only:

| Candidate | No spread filter: training net | No spread filter: holdout net | Best training-selected spread cap | Filtered training net / trades | Filtered holdout net / trades |
|---|---:|---:|---:|---:|---:|
| RSI reversal 20/80 | -$73.15 | -$28.96 | $0.50 | +$3.38 / 9 | -$2.82 / 11 |
| Bollinger/RSI fade | -$501.57 | -$205.11 | $0.25 | -$3.77 / 8 | +$0.74 / 9 |
| Supertrend 10x4 | -$1,078.62 | -$391.67 | $0.25 | -$2.25 / 4 | +$0.01 / 3 |

The spread-filtered positive holdout results are not promotions: each corresponding training result was negative, and the trade counts (3–11 per segment) are far too small to establish an edge. None of these candidates reached $50 on any reported holdout day. The unfiltered Bollinger and Supertrend variants also produced multiple $0 failure days.

**Conclusion:** using actual bid/ask candle sides made the execution-cost problem clearer; none of the three candidates generalized across training and holdout. This dataset is still minute OHLC, not tick-by-tick quotes, and the estimated commission/slippage must be replaced with the target broker's verified specifications before any promotion.


## Fourth screening cycle: spread-aware entry filter on bid/ask data

The training period was used to choose an entry spread cap from $0.25, $0.50, $0.75, $1.00, $1.50, $2.00 and $3.00. The selected cap was then evaluated unchanged on the holdout period.

| Candidate | Selected cap | Training result | Holdout result | Trades (train / holdout) |
|---|---:|---:|---:|---:|
| RSI reversal 20/80 | $0.50 | +$3.38 | -$2.82 | 9 / 11 |
| Bollinger/RSI fade | $0.25 | -$3.77 | +$0.74 | 8 / 9 |
| Supertrend 10x4 | $0.25 | -$2.25 | +$0.01 | 4 / 3 |

No candidate was positive in both segments. The tiny positive holdout results for Bollinger and Supertrend are not meaningful evidence: their training results were negative and they generated only 3–9 trades per segment. The RSI candidate's training gain did not persist in holdout.

**Decision:** spread filtering reduces some bad trades but has not revealed a repeatable edge or any $50 challenge wins. Do not promote these configurations.
