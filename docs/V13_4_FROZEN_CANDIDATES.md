# V13.4 Frozen Candidate Specification

**Classification:** Historically selected development candidates; not fresh or untouched validation.

**Source:** `SILENT_RAPID.ipynb`, cell 49A (V13.4 candidate verification), with causal filter construction in cell 48A and selection engine in cell 48B.

## Frozen candidate map

| ID | Filter | Selection method | Rank | Direction |
|---|---|---|---:|---|
| A | SESSION_EMA | ORIGINAL_THIRD | 3 | SELL |
| B | SESSION | ORIGINAL_THIRD | 3 | SELL |
| C | WICK60 | FILTERED_THIRD | 3 | SELL |
| D | SESSION_RANGE | ORIGINAL_THIRD | 3 | SELL |
| E | BELOW_EMA | ORIGINAL_THIRD | 3 | SELL |
| CONTROL | CONTROL | ORIGINAL_THIRD | 3 | SELL |

The notebook's V13.4 candidate dictionary is the authority. Do not change any of these tuples during reproduction.

## Causal signal construction recovered from cell 48A

Only SELL-side `M15_REJECTION` events are considered. The notebook looks up the V8 feature row at the signal timestamp and asserts the M15 rejection value is -1. If the feature frame contains `M5_BarTime` or `M15_BarTime`, each is asserted to be no later than the decision timestamp.

For each candidate signal:

- `session_ok`: UTC hour 12 through 16 inclusive (12:00–16:59).
- `wick60`: upper wick is at least 60% of the M15 candle range.
- `range_ok`: M15 candle range divided by M15 ATR14 is at least 1.0.
- `ema_ok`: M5 EMA9 >= EMA20 AND M15 EMA9 >= EMA20.
- `below_ema`: M5 close < M5 EMA20.
- `CONTROL`: always true.

Upper-wick percentage is `100 * (high - max(open, close)) / (high - low)`; zero-range candles yield NaN. The candidate flags are:

- `SESSION_EMA`: session_ok AND ema_ok.
- `SESSION_RANGE`: session_ok AND range_ok.
- `SESSION`: session_ok.
- `WICK60`: wick60.
- `BELOW_EMA`: below_ema.

These filters were selected after examining the same historical development data. Their definitions are causal at the signal timestamp, but their selection is subject to historical selection bias.

## Rank and method semantics from cell 48B

The engine first calls `setup12` for each candidate event using the frozen `setting131` (V13.1 `ATR_100_R3`) and selected margin model. Invalid spread, unavailable ATR, stop too small relative to spread/slippage, or other failed setup checks are skipped. Signals that cannot be afforded at the current balance are counted as rejected and skipped.

- `ORIGINAL_THIRD`: count each affordable setup before applying the filter; execute the third affordable setup only if that third setup passes the candidate filter. If the third setup fails the filter, stop searching for that day (do not replace it with a later signal).
- `FILTERED_THIRD`: apply the filter first; count qualifying affordable setups and execute the third qualifying setup.

Only one trade is taken per session/day. The frozen strategy uses SELL signals only, ATR-based stop/target from V13.1, and the V8.1 execution engine. It carries the same account balance across dates, stops after zero/negative balance or broker stop-out, and counts a daily target only when that day's net realized profit reaches $30.

## Original V13.4 reference outputs

The previously recorded development references are:

| Candidate | Final balance | Trades | Wins |
|---|---:|---:|---:|
| A | $177.76 | 17 | 11 |
| B | $174.98 | 20 | 12 |
| D | $90.10 | 11 | 7 |
| CONTROL | $100.96 | 62 | 21 |

These values are notebook development references, not independently reproduced GitHub results. B/C/D/E and CONTROL must be checked against the original outputs and trade logs before parity claims. The notebook cell 48B also contains an internal CONTROL assertion for $100.96 final, $132.05 peak, 62 trades, 21 wins, 41 losses and 2 daily target hits.

## Dependencies required before execution

The historical replay cannot be reconstructed from M1 BID/ASK quotes alone. It requires the original V8 signal/feature table (notebook path `XAUUSD_V8_SIGNALS.pkl`) or a causally equivalent reproducible feature pipeline, including:

- M15_REJECTION signal timestamps and direction.
- M5 and M15 OHLCV / bar timestamps.
- M5 ATR14, M15 ATR14, M5 RSI14.
- M5 and M15 EMA9 and EMA20.
- M5 close and M15 OHLC.
- The exact V8 signal alignment, indicator warm-up, timezone, session grouping and data joins.

Also required: exact `setting131` mapping to `ATR_100_R3`, `setup12`, `execute81`, and the 245-session V13 development dataset. Do not infer these artifacts from summary statistics.

## Reproduction gates

1. Recover the original V8 feature table or independently rebuild it from source data and verify row/timestamp/feature parity.
2. Reproduce the original 245 development-session signal candidates and frozen candidate outputs, including trade-level timestamps and prices.
3. Only then run unchanged candidates on the recovered 2024 validation dates.
4. Keep the six candidates frozen; any later changes become new strategy versions and must not overwrite this baseline.

No V13.4 candidate is approved for live execution.
