# V16 Causal Opportunity Anatomy — 2024

Status: completed exploratory analysis on the examined 178-session V16.1 Dukascopy proxy dataset. This is not a strategy replay, account simulation, or independent validation.

## Dataset and method

- Dataset: V16.1 2024 XAUUSD M1 BID/ASK, 178 included sessions, 202,920 rows.
- Quote source: Dukascopy BID/ASK; not BTCDana-native execution.
- Entry schedule: frozen V16 F/G/H schedule builder.
- Entry price for SELL: BID less $0.05 modeled entry slippage.
- Exit-side forward excursion: ASK high/low.
- MFE and MAE are measured from entry through the rest of that session. They are forward labels, never input features.
- First threshold is evaluated in chronological M1 order using the candidate stop and target plus modeled round-trip cost; stop-first is used if both thresholds are touched in one candle.
- This analysis does not model margin, affordability, broker stop-out, or account survival.

Workflow: [V16 causal opportunity anatomy](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50698193047)  
Artifact ID: `17395031906`  
Artifact name: `silent-rapid-v16-causal-opportunity-anatomy`

## First threshold results

| Candidate | Opportunities | TP first | SL/SL gap first | Session close | Ambiguous |
|---|---:|---:|---:|---:|---:|
| F | 178 | 1 (0.56%) | 158 (88.76%) | 19 (10.67%) | 0 |
| G | 178 | 27 (15.17%) | 149 (83.71%) | 2 (1.12%) | 0 |
| H | 3,191 | 76 (2.38%) | 2,335 (73.17%) | 780 (24.44%) | 0 |

For H, the 3,191 opportunities are repeated intraday candidate timestamps. Their forward windows overlap and are not independent trials. The SL/SL-gap count is 2,335 (2,326 SL + 9 SL gaps); the table's 73.17% uses the exact total of 3,191. The TP-first count includes one TP gap for H.

## Excursion distribution

All figures are price units, not USD account P/L. Median and p90 are reported to reduce sensitivity to extreme tails.

| Candidate | Median MFE to first exit | Median MAE to first exit | MFE p90 to first exit | MAE p90 to first exit | Median MFE remaining session | Median MAE remaining session | MFE p90 remaining | MAE p90 remaining | Median minutes to first outcome |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 0.648 | 1.757 | 9.120 | 2.448 | 4.164 | 5.675 | 12.930 | 14.531 | 5 |
| G | 1.940 | 3.648 | 15.590 | 4.350 | 9.415 | 13.479 | 29.283 | 31.600 | 165 |
| H | 1.880 | 3.640 | 13.700 | 4.450 | 5.800 | 7.857 | 23.392 | 25.677 | 74 |

Mean MFE / MAE remaining through session close:
- F: 6.252 / 7.393.
- G: 14.200 / 15.751.
- H: 9.815 / 10.866.

MFE/MAE to first exit is the excursion available before the stop/target/session-close outcome. Remaining-session MFE/MAE may occur after a stop or target was already reached and is not necessarily executable for the original entry.

## Interpretation

1. F's $30 target threshold was reached first on only 1 of 178 scheduled opportunities; most scheduled entries met the stop threshold first.
2. G's smaller $15 net target performed better on first-threshold frequency, but still met the stop first on most opportunities.
3. H generated many more candidate timestamps, but the larger $30 target was reached first on only 2.38% of its repeated intraday opportunities. The repeated opportunities overlap and cannot be interpreted as 3,191 independent trades.
4. Median adverse excursion exceeded median favourable excursion for all three candidates. This is consistent with the poor account-level replay but does not prove that any alternative filter will work.
5. MFE over the rest of the session can occur after a stop threshold was already reached. It must not be confused with executable profit capture; the first-threshold label is the relevant chronological comparison.

## Limitations

- This is exploratory analysis on the same 2024 period already examined; it is not untouched out-of-sample evidence.
- Dukascopy proxy quotes do not establish BTCDana fills, spreads, commissions, or stop-out behaviour.
- The data archive's historical retrieval date is 2026-12-21. Point-in-time public availability at each 2024 decision timestamp cannot be independently proven.
- M1 bars do not provide tick-perfect ordering inside a minute.
- No predictive features or thresholds were selected from this report. Any future feature selection requires chronological development/validation splits and separate untouched evaluation.

## Next research step

Build a causal feature table at each frozen candidate timestamp using only information available at or before entry, then compare winners and losers across time-of-day, prior volatility, spread/ATR, trend alignment, wick geometry, and regime. Use chronological splits and do not tune on the full 2024 period. Keep F/G/H unchanged as frozen references.


## Reproducibility rerun — 2026-12-21

A second bounded GitHub Actions run completed the same causal opportunity analysis against the immutable V16.1 dataset:
- Workflow run: [50698205316](https://github.com/Acexon1212/SILENT-RAPID-/actions/runs/50698205316)
- Artifact ID: `17395156424`
- Artifact SHA-256: `a0b18cda7eef354e18048260f6a6d903aebd880b79db995acedcd8a9a5007ffe`
- Artifact contents: `metadata.json` and `opportunities.csv`
- Metadata confirms 178 included sessions, causal entry-time features, forward-only MFE/MAE/outcome labels, and no margin/affordability/stop-out/account-survival simulation.
- The rerun's raw candidate counts match the table above: F 178, G 178, H 3,191. It remains an exploratory repeat on the same examined dataset, not new independent evidence.
