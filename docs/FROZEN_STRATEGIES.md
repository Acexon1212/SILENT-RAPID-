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


## V13.4 source extraction update (2026-12-21)

The notebook cells 48A–48B and 49A have now been inspected and their exact filter and rank semantics recorded in [V13.4 Reconstruction Specification](V13_4_RECONSTRUCTION_SPEC.md). The source definitions are more precise than the candidate labels alone: ORIGINAL_THIRD counts valid and affordable setups before testing the filter, and stops searching if the third such setup fails the filter; FILTERED_THIRD counts only qualifying valid and affordable setups. These are not interchangeable.

The source extraction does not establish parity. V8 feature construction, exact aggregation/reset behaviour, and all execution constants still need independent porting and comparison. Keep all six configurations frozen.


## V13.4 candidates A–E and CONTROL

Definitions are recovered from notebook cells 31, 32, 36, 45, 51, 54, 60, 61 and 64. The full causal feature and selection specification is in [V13.4 frozen candidate spec](V13_4_FROZEN_CANDIDATE_SPEC.md).

| Candidate | Filter | Method | Rank |
|---|---|---|---:|
| A | SESSION_EMA | ORIGINAL_THIRD | 3 |
| B | SESSION | ORIGINAL_THIRD | 3 |
| C | WICK60 | FILTERED_THIRD | 3 |
| D | SESSION_RANGE | ORIGINAL_THIRD | 3 |
| E | BELOW_EMA | ORIGINAL_THIRD | 3 |
| CONTROL | CONTROL | ORIGINAL_THIRD | 3 |

All are SELL-only M15 rejection signals. Stop distance is M5 ATR14 × 1.00, rounded to $0.01; TP distance is 3 × stop distance, rounded to $0.01. The V13.3 source semantics count valid, affordable entries before rank selection; ORIGINAL_THIRD and FILTERED_THIRD are not interchangeable.

**Status:** frozen historical candidates; definitions recovered, but original 245-session M1/feature data and full exact parity are not yet available. Do not tune on 2024.


## Implementation status update — 2026-12-21

The GitHub reference implementation now exists:
- `src/silent_rapid/v13_4_features.py`: source-derived causal M5/M15 features and A–E/CONTROL filters.
- `src/silent_rapid/v13_4_replay.py`: frozen one-trade-per-day replay, ATR14×1 stop, 3R target, $30 net cap and source rank semantics.
- `scripts/run_v13_4_candidates.py`: all 12 candidate/margin runs, saved-baseline comparison and detailed CSV/JSON exports.

These implementations are unit-tested but remain reconstructions until the original 245-session quote archive and row-level V8 feature parity are checked. The source's exact original 245-date list was not preserved separately. Do not interpret a saved aggregate match as exact trade-level parity. All candidate definitions remain frozen.
