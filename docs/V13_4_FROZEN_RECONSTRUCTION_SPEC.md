# V13.4 Frozen Candidate Reconstruction Specification

Status: source-level reconstruction from the original `SILENT_RAPID.ipynb`; not yet replay-validated in the standalone GitHub engine.

## Frozen candidates

All six candidates are SELL-only M15 rejection strategies, with a daily net target of $30, the original-third selection rule, and rank 3. The V13.4 notebook maps them as follows:

| ID | Filter | Selection method | Rank |
|---|---|---|---:|
| A | SESSION_EMA | ORIGINAL_THIRD | 3 |
| B | SESSION | ORIGINAL_THIRD | 3 |
| C | WICK60 | FILTERED_THIRD | 3 |
| D | SESSION_RANGE | ORIGINAL_THIRD | 3 |
| E | BELOW_EMA | ORIGINAL_THIRD | 3 |
| CONTROL | CONTROL | ORIGINAL_THIRD | 3 |

Both margin modes were run in the original notebook: FIXED ($4.57) and LEVERAGE (1:500). The frozen strategy definitions must not be modified during parity work.

## Base signal: M15_REJECTION

The V8 source cell defines:

- `ready15 = Tradable8 AND NewM15`.
- A bearish M15 candle is `M15_Close < M15_Open`.
- SELL rejection requires all of:
  - `M15_High > M15_High6`;
  - `M15_Close < M15_High6`;
  - `M15_UpperWick >= 0.40`;
  - bearish M15 candle.
- The signal is stored as -1 only when ready15 is true and there is no simultaneous opposing BUY signal; otherwise it is 0.

The V8 source cell also defines the BUY rejection mirror, which must remain present when rebuilding the common signal generator even though V13.4 candidates only accept SELL signals.

## Causal filter definitions from V13.3

All filters are evaluated at the M15 signal timestamp, using the notebook's V8 multi-timeframe feature row:

- `CONTROL`: always true.
- `SESSION`: UTC hour 12 through 16 inclusive (12:00–16:59).
- `WICK60`: upper-wick percentage >= 60%.
- `RANGE`: M15 candle range / M15 ATR14 >= 1.0.
- `SESSION_RANGE`: SESSION AND RANGE.
- `SESSION_EMA`: SESSION AND (M5 EMA9 >= EMA20) AND (M15 EMA9 >= EMA20).
- `BELOW_EMA`: M5 close < M5 EMA20.

For completeness, the exploratory V13.3 cell also defines WICK65, RSI (M5 RSI14 <= 60), EMA, SESSION_WICK, SESSION_RSI, SESSION_WICK_RSI. These are not among the six V13.4 frozen candidates.

Upper-wick percentage is:
`100 * (M15_High - max(M15_Open, M15_Close)) / (M15_High - M15_Low)`.
If candle range is zero, the value is NaN and WICK60 does not qualify.

Range ratio is:
`(M15_High - M15_Low) / M15_ATR14`.
Invalid/non-positive ATR yields NaN and RANGE does not qualify.

## Candidate selection and ranking

The source loops over the M15_REJECTION signal list in its original timestamp order, discarding BUY signals.

- A, B, D, E, CONTROL use `ORIGINAL_THIRD`: count eligible setup candidates (those for which `setup12` returns a valid setup and the account has sufficient funds) in their original order; the third such candidate is the selection. Its filter is then checked; if it fails, the day ends without trading. This differs from ranking only among filter-qualified candidates.
- C uses `FILTERED_THIRD`: count only candidates that pass WICK60 and are executable/affordable; select the third qualifying candidate.

At most one trade per session/day is executed. The source account engine stops after the selected trade. The exact affordability and setup calculation is inherited from notebook functions `setup12` and `execute81`, which still require an independent source-to-GitHub parity implementation.

## Exits and execution inherited from the notebook

The V13.1 setup selected `ATR_100_R3`: stop distance = M5 ATR14 × 1.0, rounded to cents by the V8.1 exits helper; target distance = stop distance × 3.0. The original V13.3 runner passes `TARGET133 = $30` as remaining daily objective. Actual execution, stop-out and net-profit calculations must match `setup12` and `execute81` from the notebook before any parity claim.

The original V8.1 constants include 0.01 lot, 1 unit exposure, 1:500 leverage, fixed margin $4.57, entry and exit commissions $0.15 each, entry and exit slippage $0.05 each, maximum spread $0.80 and assumed stop-out 50%. These are model assumptions, not verified BTCDana contract specifications.

## Original reference outputs

The continuity directive reports selected development reference values:

- A: final $177.76; 17 trades; 11 wins.
- B: final $174.98; 20 trades; 12 wins.
- D: final $90.10; 11 trades; 7 wins.
- CONTROL: final $100.96; 62 trades; 21 wins.

These are notebook-selected development results, not proof of predictive edge or independent validation. C and E reference results have not yet been independently transcribed into this spec.

## Data and parity blockers

The notebook's V13.4 cell asserts that all six candidates reproduce the original `accounts133` summary rows and original execution histories. That assertion is not transferable without the original V8 multi-timeframe feature dataset and the exact 245-session source data.

Required missing/recovered inputs include:
- Original 245-session M1 BID/ASK quotes and date manifest;
- Original V8 market/features table (including M5/M15 OHLC, EMA9/20, RSI14, ATR14, High6/Low6, UpperWick, Tradable8, NewM15 and bar-time columns);
- Exact construction of `Tradable8`, `NewM5`, `NewM15`, `M15_High6`, `M15_Low6`, `M15_UpperWick` and ATR/EMA/RSI warm-up alignment;
- Original `setup12`, `execute81`, and `COST81` source semantics.

No new V13.4 backtest should be labelled parity-verified until the above are recovered or independently rebuilt and tested. If inputs remain unavailable, preserve the candidate rules and establish a new, explicitly non-parity reference implementation.

## Source

Original repository notebook `SILENT_RAPID.ipynb`, source cells 32 (V8 signal generator), 36 (V8.1 account/execution engine), 54 (V13.1 setup), 60–64 (V13.3/V13.4 candidates and verification).
