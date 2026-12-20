# Frozen Strategies

## V16 candidates F, G, H

These definitions are frozen. No tuning on 2024.

| Candidate | Window | Side | Rank | Stop distance | Net trade target | Daily loss policy |
|---|---|---:|---:|---:|---:|---|
| F | H15 | SELL | 2 | $1.50 | $30 | CONTINUE |
| G | H02 | SELL | 4 | $3.50 | $15 | ONE_LOSS |
| H | ALL, UTC hours 02–19 | SELL | 4 | $3.50 | $30 | ONE_LOSS |

Rank is calculated among sampled eligible timestamps within each hour, before affordability checks. Sampling uses prior 30-bar mean BID range, prior 60-bar BID high-low range, eligible source indices, index >=61, and one selected timestamp per 15-minute block. Ranking is independent within each UTC hour.

## V13.4 candidates A–E and CONTROL

Requested frozen labels:

- A: SESSION_EMA / ORIGINAL_THIRD / Rank 3
- B: SESSION / ORIGINAL_THIRD / Rank 3
- C: WICK60 / FILTERED_THIRD / Rank 3
- D: SESSION_RANGE / ORIGINAL_THIRD / Rank 3
- E: BELOW_EMA / ORIGINAL_THIRD / Rank 3
- CONTROL: CONTROL / ORIGINAL_THIRD / Rank 3

Common described execution: SELL-only M15 rejection; M5 ATR14 stop distance ×1; take-profit distance 3× stop; $30 daily net cap.

**Parity incomplete:** labels alone do not fully specify indicator formulae, filter definitions, signal timestamp alignment, session reset behavior, ATR availability/rounding, and exact source-index mapping. Do not implement approximations and call them exact. Recover the original V13.4 notebook cells and source data first.
