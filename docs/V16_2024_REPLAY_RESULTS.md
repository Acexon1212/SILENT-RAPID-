# V16.1 2024 Frozen F/G/H Replay — First Results

**Status:** replay completed; software checks passed. This is a research-only historical simulation, not a live-trading result.

## Run provenance

- Replay workflow: [50695914298](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50695914298)
- Replay artifact: `silent-rapid-v16-fgh-2024-replay` (artifact ID `17394317289`)
- Result artifact SHA-256: `79b305a039faeb5d50df140d40e35aeb606b162e355988c13165073c5b6f5872`
- Historical-data recovery workflow: [50680461452](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50680461452)
- Historical-data artifact: `silent-rapid-v161-xauusd-2024` (artifact ID `17394060657`)
- Historical-data artifact SHA-256: `1425ab800a33f35bf0ff122cfa642be10e9189d4abe9b39d22cc8afbbf50e44d`
- Data window: 2024-01-02 through 2024-12-31, with 178 included sessions.

## Coverage

| Status | Sessions |
|---|---:|
| INCLUDED | 178 |
| MISSING_DOWNLOAD | 81 |
| INACTIVE | 3 |
| Total requested weekdays | 262 |

Missing and inactive dates were not inserted as zero-trade sessions. The results therefore describe the 178 available sessions, not a complete 262-weekday calendar.

## Frozen candidate results

All candidates are SELL-only and retain the frozen V16 definitions:

| Candidate | Window | Rank | Stop | Per-trade net target | Loss rule |
|---|---|---:|---:|---:|---|
| F | H15 | 2 | $1.50 | $30 | Continue |
| G | H02 | 4 | $3.50 | $15 | Stop after one loss |
| H | ALL (UTC 02–19) | 4 | $3.50 | $30 | Stop after one loss |

### Leverage mode (1:500)

| Candidate | Final | Peak | Net | Trades | Wins | Losses | Win rate | Profit factor | Max drawdown | $30 target days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | $2.84 | $15.62 | -$7.16 | 12 | 2 | 10 | 16.67% | 0.613 | 81.82% | 0 |
| G | $4.12 | $58.42 | -$5.88 | 34 | 7 | 27 | 20.59% | 0.943 | 92.95% | 0 |
| H | $4.65 | $65.38 | -$5.35 | 34 | 6 | 28 | 17.65% | 0.950 | 92.89% | 1 |

### Fixed-margin mode ($4.57)

| Candidate | Final | Net | Trades | Wins | Losses | Win rate | Profit factor | Max drawdown | $30 target days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | $4.52 | $15.62 | -$5.48 | 7 | 1 | 6 | 14.29% | 0.506 | 71.06% | 0 |
| G | $4.12 | $58.42 | -$5.88 | 34 | 7 | 27 | 20.59% | 0.943 | 92.95% | 0 |
| H | $4.65 | $65.38 | -$5.35 | 34 | 6 | 28 | 17.65% | 0.950 | 92.89% | 1 |

No candidate passed the daily challenge. Every candidate/margin combination ended below the initial $10. H reached the +$30 net daily target once, on 2024-01-03. G and H both rose above $58 at their peak before ending near $4. This is a severe profit-retention and drawdown failure, not a sustainable result.

## Execution assumptions retained

- Starting balance: $10, continuous equity; no daily reset.
- Fixed exposure: 1 unit (0.01 lot × 100 oz).
- Leverage mode: 1:500; fixed-margin comparison: $4.57.
- Entry and exit fees: $0.15 each.
- Entry slippage: $0.05; exit slippage allowance: $0.05.
- Modeled round-trip cost: $0.35 per trade.
- Maximum entry spread: $0.80.
- Stop-out level: 50% of required margin.
- No overlapping positions; no overnight positions.
- Stop-first handling when stop and target are touched in the same minute; opening gaps are handled by the source execution logic.

These are notebook model assumptions, not verified BTCDana contract specifications or executable broker fills. The price history is the recovered Dukascopy BID/ASK feed.

## Important validation limitation

The replay engine's execution and schedule logic was ported against notebook cells 53–55, and the data adapter passed automated tests. However, the original 245-session `market14/sessions151` dataset is not present in the recovered artifact. Therefore the notebook's explicit zero-mismatch schedule comparison against all 245 original sessions has **not** yet been run in this repository.

Treat these 178-session results as the first reproducible standalone replay, not as a fully parity-certified reproduction of the original notebook. Before any strategy tuning, recover the original 245-session inputs or a saved original schedule manifest and perform the zero-mismatch check. Do not interpret this result as evidence of a reliable daily-profit strategy.
