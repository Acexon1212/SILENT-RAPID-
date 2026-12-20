# V16 frozen F/G/H specification and V16.1 artifact audit

**Status:** source rules extracted and recovery artifact independently inspected. No new strategy replay has been run by this document.

## 1. Source of truth

The frozen candidate definitions are in `SILENT_RAPID.ipynb`:
- V15.2 cell 54 defines and asserts `C152`.
- V16 cell 55 copies those definitions into `frozen16` and asserts exact equality with `C152`.
- V16 calls the original `run151` and `execute81` functions. These are the required behavioral source; the newer `DailyChallenge`, sniper and pullback/reclaim wrappers are not substitutes.

## 2. Frozen candidates — do not tune

The exact tuples are:

| Candidate | Sampling window | Side | Rank | Stop distance | Net target per trade | Loss policy |
|---|---|---:|---:|---:|---:|---|
| F | H15 | SELL (-1) | 2 | $1.50 | $30.00 | CONTINUE |
| G | H02 | SELL (-1) | 4 | $3.50 | $15.00 | ONE_LOSS |
| H | ALL (hours 02–19 UTC) | SELL (-1) | 4 | $3.50 | $30.00 | ONE_LOSS |

The original V16 source asserts:
`frozen16 == C152`.

### Sampling schedule

- Windows: H02 = UTC hour 02; H15 = UTC hour 15; ALL = each UTC hour 02 through 19 inclusive.
- For each session, use BID high/low.
- Compute the prior 30-bar mean range: `(high-low).shift(1).rolling(30).mean()`.
- Compute prior 60-bar range: prior 60-bar maximum high minus prior 60-bar minimum low, both shifted one bar.
- A candidate minute requires both rolling values available and positive.
- Consider only eligible source indices from the session's precomputed `Indices`; ignore index below 61.
- At most one selected entry per 15-minute block, with block key `(UTC_hour*60 + minute)//15`.
- Rank entries independently within each UTC hour. Candidate F takes rank 2 in H15; G rank 4 in H02; H rank 4 in each hour 02–19.
- The source reproduces the old 245-session entry schedules and requires zero schedule mismatches before accepting the 2024 comparison.

## 3. Original account and execution model

The V15.1 engine used by V16 is initialized with:
- Starting balance: $10 once; account equity carries forward chronologically.
- Daily net target: $30; stop taking entries once that day's net profit reaches $30.
- Fixed lot: 0.01; modeled exposure: 1 unit (0.01 × 100 oz).
- Leverage mode: 1:500; alternative comparison mode uses fixed margin $4.57.
- Entry and exit fee assumptions: $0.15 each.
- Entry slippage: $0.05; exit slippage allowance: $0.05.
- Stop-out level: 50% of margin.
- Maximum entry spread: $0.80.
- Entry uses Ask + entry slippage for BUY and Bid − entry slippage for SELL.
- Required funds include margin, entry fee, spread and entry slippage.
- Exit evaluation is conservative stop-first when both SL and TP occur in the same minute; gaps through the stop are accounted for. Positions close by the last bar of the session; no overnight holding.
- Net trade P/L subtracts both fees and the modeled exit slippage cost.
- Sequential trades are allowed after the previous trade's exit candle; no overlapping positions.
- Candidate G/H stop after the first losing trade of a day. Candidate F may continue until the daily target, account failure or session end.
- A stop-out or zero balance terminates the continuous account. Missed dates do not reset the account.

**Important qualification:** these are notebook assumptions, not verified BTCDana contract/fee/margin facts. The source's $0.15 per-side fee assumption is unresolved against broker evidence. Results must be described as a Dukascopy-price proxy under modeled costs, not broker-executable performance.

## 4. V16.1 recovery artifact — independently checked

GitHub Actions run: `50680461452`  
Artifact: `silent-rapid-v161-xauusd-2024`  
Artifact ID: `17394060657`  
Artifact SHA-256 reported by GitHub: `1425ab800a33f35bf0ff122cfa642be10e9189d4abe9b39d22cc8afbbf50e44d`

The downloaded ZIP contains:
- `coverage_summary.csv`
- `data_quality_audit.csv`
- `download_status.csv`
- `xauusd_2024_m1_bid_ask_included.csv.gz`
- `v161_recovery_artifacts.zip` with the same core outputs and BI5 cache files.

Independent checks of the downloaded files:
- 262 weekdays in the audit denominator.
- 178 INCLUDED dates, 81 MISSING_DOWNLOAD, 3 INACTIVE.
- 202,920 included M1 rows = exactly 178 × 1,140.
- Every included date has exactly 1,140 rows.
- Included date range: 2024-01-02 through 2024-12-31.
- No negative opening spreads in the included CSV.
- Opening spread median: approximately $0.371; maximum: approximately $5.95.
- Inactive dates: 2024-01-01, 2024-03-29, 2024-12-25.
- Download status across 524 BID/ASK files: 413 DOWNLOADED, 42 HTTP_503, 37 ConnectTimeout, 32 ReadTimeout.

The 178-day figure is now confirmed from the actual artifact, not just the workflow's success status. The 81 unavailable dates remain excluded and must never be silently treated as zero-trade days. The broad spread maximum is not an entry allowance: the original strategy's $0.80 entry-spread filter still applies.

## 5. Next implementation sequence

1. Port the notebook's exact schedule builder and `execute81` / `run151` semantics into standalone repository code with explicit inputs (no notebook globals).
2. Add deterministic tests for entry schedule ranks, 15-minute de-duplication, same-minute SL/TP stop-first behavior, gap exits, spread and margin rejection, daily target lock, one-loss policy, account carry-forward, stop-out and no-overlap.
3. Reproduce the V16 161-day baseline from the original V16 results and verify the notebook's saved outputs before any expanded replay.
4. Run the unchanged F/G/H candidates on the 178 validated dates. Keep baseline and expanded samples separate and report the 81 missing dates.
5. Only then evaluate the original $30 challenge objective. No parameter search or strategy modifications in this reproduction phase.

## 6. Known notebook result — historical reference only

The saved V16 cell output reports on the original 161 included 2024 dates:
- F: 3 trades, 0 wins, final $4.45, 0 target days.
- G: 44 trades, 10 wins, 34 losses, 22.727% win rate, PF 0.953, final $3.88, 0 target days.
- H: 2 trades, 0 wins, final $2.30, 0 target days.
- No candidate passed the $30/day challenge.
- All six account-integrity checks in the saved output were marked clean.

These are the notebook's saved historical outputs, not yet independently reproduced from the current repository runner. The V16.1 expanded 178-day replay has not been run.
