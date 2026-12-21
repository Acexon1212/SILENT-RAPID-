# XAUUSD Hybrid Reference Replay — 2026-12-21

## Decision

**Do not promote any V13.4 candidate to demo execution.** The hybrid merge and frozen replay completed successfully, but the replay is descriptive research only. Every candidate failed the modeled 1% planned-risk gate, and the $30 net daily target was reached on only 2 of 252 sessions by the strongest candidates.

This is a useful negative result: it prevents a historically attractive account-growth curve from being mistaken for a risk-compliant strategy.

## Reproducibility

- Repository branch: `xauusd-demo-preparation`
- Hybrid replay workflow run: `50737166315` (success)
- Artifact: `xauusd-hybrid-reference-replay` (artifact ID `17410049497`)
- Research tests: run `50737168882` (success)
- Hybrid dataset SHA-256: `8166f82f2715e7f1039fb126506bfdf3242a6678ae3afc5931029d6bc362bc34`
- Replay: 252 included sessions, 362,880 M1 rows, 287,280 feature/decision rows, 439 base SELL rejection signals across 201 signal days.
- Coverage: 2025-12-23 through 2026-12-18.

## Data qualification

The merge includes 242 tick-mirror sessions plus 10 direct BI5 tail sessions. It preserves all source-qualified sessions instead of deleting dates to force the notebook's expected 245 count.

- Included sessions: 252 (not 245).
- Inactive dates: 3.
- Complete dates including inactive: 255 (not the notebook's expected 248).
- Four weekday dates in the mirror period remain listed as incomplete: 2026-01-20, 2026-05-13, 2026-06-19, 2026-07-03.
- The mirror contains 20,549 synthetic full-day minutes.
- Calendar status: `MISMATCH_SOURCE_DATE_COUNT`.
- Dataset classification: `HYBRID_REFERENCE_ONLY`.

This is not exact V13.4 quote/date parity, not untouched out-of-sample data, and not a TradeWill execution feed. Tick-mirror-derived M1 and direct BI5 candles have different construction paths. Do not describe this as an independent live-market validation.

## Frozen candidate results

All results below use the replay's illustrative account configuration: $10 starting balance, $30 daily net target, 0.01 lot modeled as 1.0 ounce (100 ounces per standard lot), 500:1 leverage, $4.57 fixed margin, and $0.35 modeled round-trip cost. These are research assumptions, **not verified TradeWill contract, fee, margin, or fill specifications**.

| Candidate | Trades | Wins / losses | Final balance | $30 target days | Worst day | Max floating DD | 1% planned-risk gate |
|---|---:|---:|---:|---:|---:|---:|---|
| A — SESSION_EMA | 17 | 11 / 6 | $177.76 | 2 / 252 | -$9.30 | 16.77% | FAIL (17/17 over 1%) |
| B — SESSION | 21 | 13 / 8 | $179.69 | 2 / 252 | -$9.30 | 21.44% | FAIL (21/21 over 1%) |
| C — WICK60, fixed margin | 2 | 0 / 2 | $2.09 | 0 / 252 | -$4.54 | 86.27% | FAIL (2/2 over 1%; 1 stop-out) |
| C — WICK60, leverage | 11 | 5 / 6 | $22.32 | 0 / 252 | -$6.72 | 51.33% | FAIL (11/11 over 1%) |
| D — SESSION_RANGE | 11 | 7 / 4 | $90.10 | 1 / 252 | -$9.30 | 37.67% | FAIL (11/11 over 1%) |
| E — BELOW_EMA, fixed margin | 7 | 5 / 2 | $59.56 | 0 / 252 | -$5.96 | 22.94% | FAIL (7/7 over 1%) |
| E — BELOW_EMA, leverage | 5 | 3 / 2 | $23.06 | 0 / 252 | -$5.96 | 52.25% | FAIL (5/5 over 1%) |
| CONTROL, fixed margin | 66 | 22 / 44 | $92.71 | 2 / 252 | -$11.05 | 45.61% | FAIL (66/66 over 1%) |
| CONTROL, leverage | 66 | 22 / 44 | $92.71 | 2 / 252 | -$11.05 | 45.61% | FAIL (66/66 over 1%) |

The daily diagnostics for candidate A report 2 target days out of 252 (0.7937%), a 5-session circular moving-block bootstrap 95% interval of 0–1.9841% for target-hit frequency, mean daily net of $0.66571, and a 95% bootstrap interval of $0.2031–$1.2186. These are conditional descriptive estimates from a historically selected candidate and hybrid reference dataset; they do not establish future expectancy. Candidate A's median daily net was $0, and 250 sessions missed the target.

Aggregate baseline matches are not exact trade-level parity. Candidate B and CONTROL did not match their saved aggregate baselines; other candidates' aggregate matches do not repair the missing original per-trade quote hashes or exact original date list.

## Risk conclusion

At the modeled $10 balance, a $0.35 round-trip cost alone equals 3.5% of starting equity before stop movement. The replay's planned risk was above 1% on every trade for every candidate. Candidate A's median planned risk was 5.2161% of current balance and maximum was 32.6%.

Therefore the attractive final balances for A and B are not valid evidence of a risk-compliant system. They are outcomes under an aggressive, illustrative exposure model. No strategy is approved for automated demo execution based on this replay.

## Next research gate

1. Verify TradeWill's actual XAUUSD contract size, tick size/value, minimum volume, volume step, commission, spread, swap, leverage, margin and stop-out rules from the broker's own symbol specification.
2. Re-run affordability and position sizing with verified broker values. If the minimum tradable exposure cannot satisfy the 1% risk budget after realistic costs, reject the $10 account configuration rather than relaxing the risk limit.
3. Resolve the four incomplete mirror-period weekdays and the 245-vs-252 source-calendar discrepancy without fabricating candles or deleting valid sessions.
4. Build chronological walk-forward and untouched holdout tests, cost stress tests, and execution sensitivity checks before considering a demo-only EA.
5. Keep the EA/demo boundary closed until those gates pass. No live trading, no martingale, no grid, no averaging down, and no forced daily trades.

## Scope

This report documents the successful research replay only. It does not authorize merging PR #3, deploying an EA, or placing any trade.
