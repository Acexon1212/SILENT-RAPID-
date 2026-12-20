# EMA Out-of-Sample Review — 2026-12-08 to 2026-12-14

## Decision

Reject the frozen EMA20/EMA50 pullback candidate with the $0.55 first-quote spread cap. It failed on independent Dukascopy XAUUSD ticks under the locked assumptions. Do not tune this same validation period and present the result as out-of-sample again.

Research only. This is not BtcDana executable data and does not validate live profitability.

## Locked protocol

- UTC data window: 2026-12-08 through 2026-12-14 inclusive.
- Strategy: completed M1 EMA20/EMA50 pullback; ATR14 stop 1.2x; target 1.5x; maximum hold 10 minutes.
- Size: 0.01 lot.
- Assumed value: $100 per $1 price movement per 1.00 lot (provisional).
- Opening fee: $15 per lot; slippage: $0.02 per side; entry latency: 250 ms.
- Compared baseline, first-quote skip above $0.55, and wait-for-spread at $0.55.
- WAT challenge offset: UTC+1; $10 start, $50 target, $0 failure.

## Summary

| Policy | Trades | Wins | Losses | Win rate | Net P/L | Expectancy | Profit factor | Days won / failed / unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 164 | 63 | 101 | 38.41% | -$68.751 | -$0.419 | 0.743 | 0 / 6 / 0 |
| First-quote skip $0.55 | 103 | 37 | 66 | 35.92% | -$58.246 | -$0.565 | 0.677 | 0 / 5 / 1 |
| Wait for $0.55 | 139 | 53 | 86 | 38.13% | -$65.825 | -$0.474 | 0.730 | 0 / 5 / 1 |

No policy made a profit. The spread filter reduced total loss versus baseline, but worsened expectancy and profit factor. Waiting also failed to produce an edge.

## Candidate trade anatomy: first-quote skip $0.55

### Direction

| Side | Trades | Net P/L | Mean P/L |
|---|---:|---:|---:|
| BUY | 47 | -$31.068 | -$0.661 |
| SELL | 56 | -$27.178 | -$0.485 |

Both directions lose. Removing only BUY or only SELL is not supported as a fix by this sample.

### Exit reason

| Exit | Trades | Net P/L | Mean P/L |
|---|---:|---:|---:|
| Stop loss | 61 | -$175.975 | -$2.885 |
| Take profit | 33 | +$117.146 | +$3.550 |
| Time exit | 9 | +$0.583 | +$0.065 |

Stop losses dominate. This is consistent with the low win rate and negative expectancy. A new candidate should investigate entry quality and stop placement, not simply widen targets or increase size.

### Executable-side MFE/MAE audit

Excursions were recomputed from the downloaded tick file for each of the 103 candidate trades, from entry through exit. BUY positions use Bid and SELL positions use Ask. At 0.01 lot and the provisional $100 per $1 move per 1.00 lot, $1 of price movement corresponds to $1 of account P/L before costs.

| Outcome | Trades | Median favourable excursion | Median adverse excursion |
|---|---:|---:|---:|
| Losing trades | 66 | $0.692 | $2.524 |
| Winning trades | 37 | $3.285 | $1.390 |
| Stop-loss exits | 61 | $0.540 | $2.547 |
| Take-profit exits | 33 | $3.285 | $1.350 |
| Time exits | 9 | $2.210 | $2.140 |

The losing trades generally experienced substantially more adverse movement than favourable movement. This points to weak entry selection rather than merely a spread threshold problem. It does not prove that a wider stop or different target would help; changing exits without a fresh test risks disguising poor entries.

### Entry spread buckets

| Fill-time spread | Trades | Net P/L | Mean P/L |
|---|---:|---:|---:|
| <= $0.40 | 20 | +$5.003 | +$0.250 |
| $0.40–$0.45 | 27 | -$11.233 | -$0.416 |
| $0.45–$0.50 | 27 | -$30.163 | -$1.117 |
| $0.50–$0.55 | 29 | -$21.853 | -$0.754 |

The <=$0.40 subset is only 20 trades and is a post-hoc slice of this validation sample. It is a hypothesis for a future, separately locked test—not a selected trading threshold.

### WAT time-of-day observation

The sample's hourly outcomes are uneven, with a cluster of losses in early WAT hours and some positive hours later in the day. These are small, post-hoc groups and must not be used to select a session filter from this same validation. Any session hypothesis requires a new chronological holdout.

## Daily challenge accounting

The workflow summary reports 0 wins, 5 failures, and 1 unresolved challenge day for the $0.55 skip candidate. The trade audit's realized P/L grouped by WAT challenge date is:

| WAT challenge date | Trades | Realized net P/L |
|---|---:|---:|
| 2026-12-08 | 56 | -$11.591 |
| 2026-12-09 | 6 | -$11.018 |
| 2026-12-10 | 12 | -$11.435 |
| 2026-12-11 | 13 | -$11.574 |
| 2026-12-14 | 15 | -$10.121 |
| 2026-12-15 (partial spillover from final UTC date) | 1 | -$2.507 |

The final UTC date crosses midnight WAT, so the requested UTC interval spans part of December 15 in WAT. The last partial challenge is unresolved. The audit omits dates with no completed trades; it should not be mistaken for a seven-day sequence of seven active sessions. Challenge P/L may exceed -$10 because the final completed trade can cross the zero-balance threshold before the simulator clamps the balance at zero.

## Next research direction

1. Keep this validation sealed; do not retune against it.
2. Use the existing stop/target and excursion diagnostics on this candidate to determine whether losses are mostly immediate adverse movement, delayed reversals, or time exits.
3. Review causal entry confirmation and volatility/trend regime as hypotheses only. Do not remove a side or session based on this one sample.
4. Build one alternative entry candidate with explicit causal rules, then evaluate it on a fresh chronological period.
5. Calibrate contract value, commission, spread, slippage, swap, and rollover to BtcDana before treating dollar P/L as broker-realistic.

## Source artifacts

- GitHub Actions run: https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50606565598
- Artifact: `silent-rapid-ema-oos-validation-2026-12-08-to-2026-12-14`
- Files: `oos_validation_summary.csv`, `oos_trade_audit.csv`, `validation_protocol.txt`

