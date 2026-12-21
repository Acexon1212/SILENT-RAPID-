# V13.4 Frozen Candidate Reconstruction Specification

**Source:** `SILENT_RAPID.ipynb`, cells 31, 32, 36, 45, 51, 54, 60, 61 and 64.  
**Classification:** historically selected development candidates; not independent validation and not a proven predictive edge.  
**Status:** definitions recovered; exact replay blocked until the original 245-session M1/feature inputs or an equivalent verified source dataset are available.

## Frozen candidate map

| Candidate | Filter | Selection method | Rank |
|---|---|---|---:|
| A | SESSION_EMA | ORIGINAL_THIRD | 3 |
| B | SESSION | ORIGINAL_THIRD | 3 |
| C | WICK60 | FILTERED_THIRD | 3 |
| D | SESSION_RANGE | ORIGINAL_THIRD | 3 |
| E | BELOW_EMA | ORIGINAL_THIRD | 3 |
| CONTROL | CONTROL (always true) | ORIGINAL_THIRD | 3 |

Both margin models are part of the original verification: `FIXED` ($4.57) and `LEVERAGE` (entry price × 1 oz / 500). The original notebook asserted the two models' baseline summaries for each candidate, but C showed materially different fixed/leverage outcomes because affordability changes the sequence.

## Base M15 rejection signal

The source's V8 multi-timeframe engine creates completed M5 and M15 BID candles from M1 BID data:

- Resample using `15min`, `label="right"`, `closed="left"`, `origin="start_day"`; require exactly 15 source M1 rows.
- Each UTC day is processed separately. Indicator warm-up does not carry across missing dates or sessions.
- Higher-timeframe candles are forward-filled to M1 timestamps with a 14-minute tolerance. Their label is the candle close time; the engine checks the referenced bar time is not later than the decision timestamp.
- M15 EMA9/20/50, ATR14 and RSI14 are calculated from M15 BID closes/highs/lows. ATR and RSI use Wilder-style exponential smoothing (`alpha=1/14`, `adjust=False`, `min_periods=14`); EMA uses `ewm(span=n, adjust=False, min_periods=n)`.
- `M15_High6` is the rolling maximum of the preceding six M15 highs, shifted by one completed M15 candle. `M15_Low6` is analogous.
- M15 upper wick ratio is `(high - max(open, close)) / (high - low)`; zero-range candles are undefined.

A SELL rejection is generated only when all are true at a completed M15 boundary:

1. Current M15 high exceeds the previous-six-M15-high level.
2. Current M15 close is below that previous-six-high level.
3. M15 upper-wick ratio is at least 0.40.
4. Current M15 candle is bearish (close < open).
5. The M1 decision row is both `Tradable8` and `NewM15`.

The V8 tradable gate requires UTC hour 01 through 19, opening BID/ASK spread from $0 to $0.80, the previous M1 candle to have been active, consecutive one-minute timestamps, and excludes the final 19:59 M1 entry.

## Candidate filters

Each SELL rejection signal is evaluated using only information available at its entry timestamp:

- `SESSION`: UTC hour 12 through 16 inclusive.
- `WICK60`: M15 upper-wick percentage >= 60.
- `RANGE`: M15 candle range / M15 ATR14 >= 1.0.
- `RSI`: M5 RSI14 <= 60.
- `EMA`: M5 EMA9 >= M5 EMA20 AND M15 EMA9 >= M15 EMA20.
- `BELOW_EMA`: M5 close < M5 EMA20.
- `SESSION_RANGE`: SESSION AND RANGE.
- `SESSION_EMA`: SESSION AND EMA.
- `CONTROL`: always true.

The source computes wick percentage as `100 * (M15 high - max(M15 open, M15 close)) / M15 range`. It separately checks that M5 and M15 bar timestamps are not later than the M1 decision time.

## Exit and execution settings

- Source setting: `ATR_100_R3` = M5 ATR14 × 1.00 stop multiplier; take-profit = stop distance × 3.00.
- Both distances are rounded to two decimals.
- Fixed lot 0.01, contract 100 oz/lot, exposure 1 oz-equivalent.
- Entry BUY uses ASK + $0.05; SELL uses BID - $0.05.
- Entry commission $0.15; exit commission $0.15; exit slippage $0.05 per ounce. The source's round-trip exit-side cost constant is `COST81 = ENTRY_FEE81 + EXIT_FEE81 + EXIT_SLIP81 × UNITS81 = $0.35`; the entry requirement separately includes entry fee and spread plus entry slippage.
- Maximum spread $0.80.
- Margin: either fixed $4.57 or entry × exposure / 500.
- Required balance = margin + $0.15 entry fee + (spread + $0.05 entry slippage) × exposure.
- Source stop-out distance = (balance - entry fee - margin × 50%) / exposure. Effective stop is the lesser of ATR stop and stop-out distance.
- Effective target is capped by remaining daily objective plus modeled round-trip costs.
- Opening gaps are handled at the opening quote; if stop and target are both reached inside one M1 bar, stop-first execution is used and ambiguity is flagged.
- Positions close within the same UTC session; no overnight holding.

These are the original notebook's simulation rules, not independently verified BTCDana contract or fill specifications. The source engine's exact assumptions must be ported and unit-tested before parity is claimed.

## Selection/rank semantics — important

The original V13.3 `run133` implementation first calls `setup12`. A candidate is ignored if setup is invalid (spread, missing ATR, stop too small relative to spread/slippage, or final-bar entry). It is also ignored for rank purposes if current balance cannot afford the required margin and opening costs.

- `ORIGINAL_THIRD`: increment the counter for each valid, affordable M15 rejection candidate regardless of whether its filter passes. Only the third such candidate is considered; if its filter fails, the day stops without searching later signals.
- `FILTERED_THIRD`: only candidates passing the filter increment the counter; execute the third qualifying candidate.
- Only one trade per day is possible in V13.3's engine.
- The daily target is $30 net. The source V13.3 engine evaluates the one selected trade with `execute81` and stops the account after zero balance or stop-out.

Do not replace this with a simple third raw signal or third filter match; that would change the historical strategy.

## Source-reported V13.4 baseline results

| Candidate | Final balance | Trades | Wins | Losses |
|---|---:|---:|---:|---:|
| A | $177.76 | 17 | 11 | 6 |
| B | $174.98 | 20 | 12 | 8 |
| D | $90.10 | 11 | 7 | 4 |
| CONTROL | $100.96 | 62 | 21 | 41 |

These figures are saved notebook outputs on the original 245-session development dataset. They are not reproduced by the current GitHub engine and are not validation evidence. Candidate C's fixed-margin run failed at $2.09 after 2 trades, while its leverage run ended at $20.38 after 10 trades; Candidate E also had different fixed/leverage outcomes. All six candidates must be replayed separately in both margin modes.

## Reproduction gate

Before running the six candidates on 2024, the GitHub implementation must:

1. Recreate the V8 M5/M15 feature frame from M1 BID/ASK quotes with exact resampling, warm-up, alignment and tradable masks.
2. Reproduce M15 rejection timestamps and each filter flag on the original 245-session input if that input or its signal manifest is recovered.
3. Port `setup12`, `execute81`, and `run133` semantics, including affordability-before-rank and stop-first execution.
4. Match the notebook's saved V13.4 245-session trade and account summaries before freezing the port.
5. Only then evaluate A–E and CONTROL on the same recovered 2024 sessions, without parameter tuning.

If original 245-session quotes/features cannot be recovered, report parity as unverified and run only as a clearly labeled independent reference implementation. Never tune these candidates on 2024 to recover their original results.


## Original development calendar provenance

The source V5 notebook output (cell 20) reports 248 complete sessions with 600 one-minute rows each from 08:00 to 17:59 UTC, and three inactive sessions excluded: 2025-12-25, 2026-01-01 and 2026-04-03. The resulting 245-session development sample spans 2025-12-23 through 2026-12-18. The original standalone 245-date list was not preserved. GitHub reconstructs it from raw BI5 quotes using these source rules; a matching count and endpoints is a rule/aggregate match, not independent exact date-list parity.


## GitHub reference implementation status

The source-derived feature builder is `src/silent_rapid/v13_4_features.py`; the frozen one-trade-per-day account replay is `src/silent_rapid/v13_4_replay.py`; the all-candidate report runner is `scripts/run_v13_4_candidates.py`. The replay compares all 12 candidate/margin variants against saved V13.4 cell 64 aggregates and first-trade references. This is aggregate comparison only because the original full date list, Colab quote files and per-trade hashes were not preserved.


## Saved Colab V13.4 baseline aggregates (cell 64)

These are source-reported results from the original notebook, not yet independently reproduced by the GitHub implementation. Fixed-margin and 1:500 leverage results were identical for A, B, D and CONTROL.

| Candidate | Margin | Final | Peak | Trades | Wins | Losses | $30 target days | Failed | First trade / net |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| A | Fixed | $177.76 | $177.76 | 17 | 11 | 6 | 2 | No | 2026-01-09 / +$8.38 |
| A | Leverage | $177.76 | $177.76 | 17 | 11 | 6 | 2 | No | 2026-01-09 / +$8.38 |
| B | Fixed | $174.98 | $174.98 | 20 | 12 | 8 | 2 | No | 2026-01-09 / +$8.38 |
| B | Leverage | $174.98 | $174.98 | 20 | 12 | 8 | 2 | No | 2026-01-09 / +$8.38 |
| C | Fixed | $2.09 | $10.00 | 2 | 0 | 2 | 0 | Yes | 2026-01-15 / -$3.37 |
| C | Leverage | $20.38 | $42.52 | 10 | 4 | 6 | 0 | No | 2026-05-05 / +$5.47 |
| D | Fixed | $90.10 | $90.10 | 11 | 7 | 4 | 1 | No | 2026-01-09 / +$8.38 |
| D | Leverage | $90.10 | $90.10 | 11 | 7 | 4 | 1 | No | 2026-01-09 / +$8.38 |
| E | Fixed | $59.56 | $59.56 | 7 | 5 | 2 | 0 | No | 2026-01-26 / +$15.07 |
| E | Leverage | $23.06 | $23.06 | 5 | 3 | 2 | 0 | No | 2026-06-15 / +$12.49 |
| CONTROL | Fixed | $100.96 | $132.05 | 62 | 21 | 41 | 2 | No | 2026-01-09 / +$8.38 |
| CONTROL | Leverage | $100.96 | $132.05 | 62 | 21 | 41 | 2 | No | 2026-01-09 / +$8.38 |

None of the 12 candidate/margin variants passed the 245-session daily-target challenge. Positive final balances are not proof of the required daily objective: target days were only 0–2 out of 245. CONTROL also gave back part of its $132.05 peak and finished at $100.96. These figures are historical development outputs, not validated predictive performance.
