# V16 Causal Opportunity Anatomy — 2024 Exploratory Results

**Workflow:** `50698276188` (success)  
**Artifact:** `17394982374` (`silent-rapid-v16-causal-opportunity-anatomy`)  
**Dataset:** V16.1 recovered Dukascopy XAUUSD M1 BID/ASK, 178 included sessions, 202,920 rows.  
**Classification:** exploratory analysis on already examined 2024 data; not untouched out-of-sample validation.

## What this experiment measures

Each frozen F/G/H schedule timestamp is treated as a separate hypothetical opportunity. Entry features are known at or before the entry timestamp. The script then labels the forward path using executable ASK-side prices for SELL exits. It records the first stop/target threshold or session close, MFE/MAE up to that modeled exit, and MFE/MAE across the remaining session separately.

This is **not** a continuous-account replay. It does not enforce account affordability, margin, stop-out, sequential position overlap, or one-trade-per-day limits. H has many scheduled opportunities per date; they are not independent account trades. Results use Dukascopy proxy quotes, not BTCDana-native fills.

## First threshold outcome

| Candidate | Raw scheduled opportunities | TP first (incl. gap) | SL first (incl. gap) | Session close | Intrabar ambiguous |
|---|---:|---:|---:|---:|---:|
| F — H15 rank 2, $1.50 stop, $30 target | 178 | 1 (0.6%) | 158 (88.8%) | 19 (10.7%) | 0 |
| G — H02 rank 4, $3.50 stop, $15 target | 178 | 27 (15.2%) | 149 (83.7%) | 2 (1.1%) | 0 |
| H — ALL rank 4, $3.50 stop, $30 target | 3,191 | 76 (2.4%) | 2,335 (73.2%) | 780 (24.4%) | 0 |

SL first includes `SL_GAP`; TP first includes `TP_GAP`. Percentages use each candidate's raw scheduled-opportunity count, not the number of account trades in the frozen replay.

## Excursion and time-to-first-outcome diagnostics

Price units are USD per ounce. MFE/MAE are measured on the executable ASK side for SELLs and bounded through the first modeled exit. The remaining-session columns are separate market-context labels and must not be mistaken for excursion while a position remains open.

| Candidate | Median MFE to exit | Median MAE to exit | Median minutes to first outcome |
|---|---:|---:|---:|
| F | $0.648 | $1.757 | 5 |
| G | $1.940 | $3.648 | 165 |
| H | $1.880 | $3.640 | 74 |

## Interpretation

- F's $30 target was reached first on only 1 of 178 raw scheduled opportunities; most reached the $1.50 stop first.
- G's smaller $15 net target was reached first on 27 of 178 opportunities, but the $3.50 stop was reached first on 149.
- H's 3,191 schedule timestamps are not 3,191 trades in one account. Only 76 reached the $30 target threshold before the $3.50 stop; 780 ended the session without either threshold being reached.
- A favourable MFE somewhere later in the session does not mean the candidate could hold through the earlier stop. That is why the report separates MFE/MAE through first exit from the full remaining-session excursion.
- This analysis does not establish positive expectancy, account survival, or daily target feasibility. It does not justify changing the frozen candidates.

## Next research step

Join these causal entry-time records with pre-entry volatility, spread, range, session and market-state features, then compare target-first versus stop-first outcomes with chronological, non-overlapping validation. Keep forward labels out of the feature set. Only after the original 161-date parity gate is addressed should these 2024 observations guide new exploratory hypotheses; do not retune F/G/H on this sample.
