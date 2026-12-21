# V13.4 Frozen Candidate Reconstruction Specification

**Status:** source-code extraction complete; independent implementation and parity NOT yet complete.  
**Source:** `SILENT_RAPID.ipynb`, V13.3 cells 48A–48D and V13.4 cell 49A.  
**Classification:** historically selected development candidates, not untouched validation.

## Frozen configurations

| ID | Filter | Selection method | Rank | Direction |
|---|---|---|---:|---|
| A | SESSION_EMA | ORIGINAL_THIRD | 3 | SELL |
| B | SESSION | ORIGINAL_THIRD | 3 | SELL |
| C | WICK60 | FILTERED_THIRD | 3 | SELL |
| D | SESSION_RANGE | ORIGINAL_THIRD | 3 | SELL |
| E | BELOW_EMA | ORIGINAL_THIRD | 3 | SELL |
| CONTROL | CONTROL | ORIGINAL_THIRD | 3 | SELL |

All candidates inherit the V13.1 setting `ATR_100_R3`: stop distance is M5 ATR14 × 1.0, rounded to 2 decimals; target distance is stop distance × 3, rounded to 2 decimals. The account starts once at $10, daily net target is $30, fixed lot is 0.01 (one ounce exposure), and both fixed-margin and 1:500 leverage modes are reported separately.

## Causal signal and filter definitions from notebook source

The candidate universe is the SELL side of `M15_REJECTION` in the V8 signal dataframe. A signal is only admitted on a tradable completed M15 boundary. The source asserts that the M5 and M15 source-bar timestamps are no later than the decision timestamp.

For every candidate signal at timestamp `time`, the filter inputs are taken from the V8 row at that timestamp:

- `wick_pct = 100 * (M15_High - max(M15_Open, M15_Close)) / (M15_High - M15_Low)`; undefined if range is zero.
- `range_atr = (M15_High - M15_Low) / M15_ATR14`; undefined if ATR is not positive.
- `session_ok = 12 <= UTC hour < 17`.
- `wick60 = wick_pct >= 60`.
- `range_ok = range_atr >= 1.0`.
- `ema_ok = M5_EMA9 >= M5_EMA20 AND M15_EMA9 >= M15_EMA20`.
- `below_ema = M5_Close < M5_EMA20`.
- `CONTROL = True`.

Candidate filters:
- A / SESSION_EMA = session_ok AND ema_ok.
- B / SESSION = session_ok.
- C / WICK60 = wick60.
- D / SESSION_RANGE = session_ok AND range_ok.
- E / BELOW_EMA = below_ema.

The source also computes WICK65, RSI, RANGE, EMA and other combined filters for exploration; they are not substituted into these six frozen configurations.

## Selection semantics — important

The notebook's `run133` first iterates the SELL candidate list in chronological order and calls `setup12` for each candidate. A candidate whose setup is invalid (spread, ATR/stop, etc.) is skipped and does not increment the rank count. A setup that is valid but unaffordable is skipped and does not increment the rank count either.

For `ORIGINAL_THIRD`:
1. Increment the rank counter for each valid, affordable setup.
2. Ignore the first two.
3. At the third, execute only if its filter qualifies.
4. If the third does not qualify, mark the day filtered and stop searching that day. Do not search for a later qualifying signal.

For `FILTERED_THIRD`:
1. Ignore signals whose filter does not qualify.
2. Among qualifying signals, count valid, affordable setups.
3. Execute the third qualifying setup.
4. If fewer than three qualify, no trade that day.

This rank is not a rank over raw signal timestamps, and must not be reinterpreted as “third signal of the day” without the validity/affordability gates.

## Execution inherited from V13.1/V12

- Entry spread must be non-negative and no greater than $0.80.
- BUY enters ASK + $0.05; SELL enters BID - $0.05.
- Entry fee $0.15; exit fee $0.15; exit slippage/cost allowance is embedded in `COST81` and must be verified from its original definition before porting.
- Primary margin: entry × 1 / 500. Secondary fixed margin: $4.57.
- Required funds: margin + entry fee + (spread + entry slippage) × one-ounce exposure.
- Position size remains 0.01 lot / one ounce.
- Stop-out floor 50% of required margin. The engine caps effective stop distance at the margin stop-out distance.
- Exit target is capped at remaining daily net objective after costs.
- BID/ASK executable OHLC is used: SELL marks/exists against ASK; BUY against BID.
- Opening gaps are evaluated before intrabar high/low. If both SL and TP are reachable within an M1 bar, stop-first is used and ambiguity is flagged.
- At final session bar, any open trade is closed at that bar's executable close; no overnight holding.
- One trade maximum per session/day for these candidates.

The above is a source-derived summary, not proof that the current standalone V16 engine is execution-identical. Do not merge V13.4 onto the V16 engine until cost constants and stop-out/gap behaviour are cross-checked line-by-line.

## Notebook reference results (development reference only)

- A: final $177.76, 17 trades, 11 wins.
- B: final $174.98, 20 trades, 12 wins.
- D: final $90.10, 11 trades, 7 wins.
- CONTROL: final $100.96, 62 trades, 21 wins.

These values are historical reference outputs, not results of the new GitHub implementation. The V13.4 notebook cell verifies its candidate outputs against V13.3 accounts; it does not make these candidates independently validated predictive strategies.

## Required reconstruction gates

1. Recover the source 245-session quote archive and its manifest, or document a new independently versioned quote dataset.
2. Recreate the original per-day V8 feature dataframe, including exact M5/M15 aggregation boundaries, indicator warm-up/reset behaviour, Tradable8, NewM5/NewM15, and signal alignment.
3. Recreate V13.1 setup and V12 execution semantics, including exact `COST81`, `ENTRY_FEE81`, `ENTRY_SLIP81`, `STOP_OUT81`, `FIXED_MARGIN81`, `MAX_SPREAD81`, `EPS81`, and quote column order.
4. Reproduce CONTROL's 62 trades, 21 wins, final $100.96, peak $132.05, and exact entry/exit timestamps and profits on the original 245-session dataset before considering V13.4 parity established.
5. Only then run A–E and CONTROL on the same 2024 date-matched sessions with frozen parameters.
6. Report quote provenance and checksums, available/evaluated sessions, target hits, missed days, margin rejections, stop-outs, closed and floating drawdown, and all failed runs.

## Prohibited shortcuts

- Do not use current or future candle values before their completion.
- Do not replace original M5/M15 aggregation or indicator reset rules with generic resampling defaults.
- Do not silently count raw signals instead of valid-and-affordable setups.
- Do not change ranks, filters, ATR multiplier, reward multiple, lot size, or costs to match reference balances.
- Do not label notebook reference results as GitHub replay results.
- Do not use the 2024 validation period to tune the frozen candidates.
