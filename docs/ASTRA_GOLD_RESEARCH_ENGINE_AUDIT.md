# Astra Gold Research Engine HTML — source audit and GitHub continuation

Source inspected: the user-uploaded saved Arena page containing Astra's Gold Research Engine master plan and appended research conversation. This is a documentation and roadmap artifact, not a self-contained executable trading engine.

Canonical objective for this continuation: the original Version 16 objective — XAUUSD, BTCDana, $10 initial equity, $30 net profit per eligible trading day, fixed 0.01 lot, 1:500 leverage, one position maximum, multiple sequential trades permitted, no deposits, no resets, no overnight positions, and modeled costs, margin and stop-out. The later $50 Mode D transcript is a separate proposal and is not the active target.

## 1. What the HTML contains

The HTML is a long-form research master plan plus pasted Astra conversation history. It includes a 12-phase research roadmap, proposed Gold Research Engine architecture, success criteria, V14–V16 result summaries, V16.1/V16.2 next steps, and several challenge variants.

It is not a complete source-code repository or executable backtester. The saved HTML contains no runnable trading-engine implementation; notebook code snippets and cell descriptions appear as content, but the full Colab runtime state and all dependent files are not embedded as a ready-to-run package.

## 2. Original $30 challenge requirements

- Starting equity: $10 once.
- Daily net objective: $30.
- Instrument: XAUUSD; broker: BTCDana.
- Leverage: 1:500.
- Lot size: fixed 0.01.
- BUY and SELL allowed.
- Maximum one simultaneous position; sequential trades allowed.
- No martingale, deposits, account resets or overnight positions.
- Commission, spread, slippage, margin and broker stop-out modeled.
- Stop new entries once the daily net target is reached.
- A missed daily target does not justify resetting the account; continue from actual remaining equity.

The balance ladder in the source is arithmetic, not a forecast: $40 after one successful day, $70 after two, $100 after three, and $7,360 after 245 consecutive $30 days. It must never be presented as an expected outcome.

## 3. Astra's 12 research phases

| Phase | Research scope | GitHub implementation / next work |
|---|---|---|
| 1. Historical data | 2020–2026 market regimes, missing candles, invalid prices, spreads, gaps, holidays, timestamps, source discrepancies; reserve unseen data | V16.1 2024 BID/ASK recovery workflow exists; expand date coverage only after auditing source integrity and session conventions |
| 2. Broker execution | BTCDana commission both sides, margin, stop-out, spread, slippage, latency, restrictions, contract details; cost stress $0.00–$1.00 | Broker profile and MT5 diagnostic utilities exist; assumptions remain explicitly unverified where broker evidence is missing |
| 3. Opportunity anatomy | Prior 1/3/5/15/30/60-minute, 4H and previous-day movement; acceleration, persistence, range and opportunity context | Add causal feature/diagnostic datasets only after data pipeline is reliable |
| 4. Price action / structure | Market structure, liquidity sweeps, order blocks, FVG/ICT-style hypotheses | Existing signal modules are partial; formalize each hypothesis and test without lookahead |
| 5. Quantitative strategies | Technical and quantitative strategy families | Existing EMA, alternative, regime and sniper experiments cover only a subset; port notebook candidates before inventing new ones |
| 6. Multi-timeframe intelligence | Combine lower- and higher-timeframe context | Existing research is partial; require completed bars and timestamp-aligned M1/M5/M15/H1/H4 features |
| 7. First-trade survival | Protect the initial $10 account and test first-trade failure risk | Build explicit account/margin/stop-out regression tests using fixed 0.01 lot |
| 8. Multiple-trade daily engine | Sequential trades, remaining target calculation, eligibility and daily profit lock | Existing replay has daily accounting but is not a verified reproduction of Astra's V14.1 engine; port and regression-test |
| 9. Risk and profit preservation | Stop-loss, profit protection, account protection | Existing risk controls are partial; do not let risk controls disguise negative expectancy |
| 10. AI / ML | Feature generation, model training, probability estimation, calibration and model comparison | Defer until causal labels, leakage controls and sufficient clean data exist |
| 11. News / external intelligence | Economic calendar, event risk, news-related conditions | Not implemented as a validated research input; add only with timestamped historical sources |
| 12. Final validation | Unseen historical tests, walk-forward, Monte Carlo, sensitivity and forward demo | Existing OOS/forward-freeze documents exist; maintain sealed holdouts and report all failed experiments |

## 4. Important source findings

The HTML reports the following notebook results. These are source-reported values, not yet independently reproduced in this repository:

- V14/V14.1 perfect-hindsight feasibility: 245/245 dates, ending balance around $7,360. This used future knowledge and is not a predictive result.
- V15.1 selected results: $187.65 under the fixed-margin selected model and $126.70 under the leverage selected model.
- Rule-based daily-target coverage reported as 33/245 (fixed margin) and 18/245 (leverage); Candidate A reached 2/245.
- V16 reports F/G/H all losing on the available 2024 sample. Candidate G: $10 start, $3.88 end, 44 trades, 10 wins, 34 losses, 22.73% win rate, PF 0.953, 93.46% maximum closed-balance drawdown, zero daily target hits.
- V16 data coverage: 262 requested weekdays, 161 included, 100 missing-download, one inactive. This is incomplete-year validation and must not be described as complete 2024 evidence.
- V16.1 recovery is described as automatic, but its notebook cell had no saved execution output. GitHub's replacement recovery workflow must be run and its artifact inspected.
- The HTML explicitly says a reliable predictive strategy has not been established.

## 5. Reconcile $30 vs later $50 Mode D

The uploaded HTML contains more than one challenge definition. Its Version 16 master-plan section is the active scope for this work: $30/day with fixed 0.01 lot. The appended later Mode D conversation describes $50/day with a different dynamic-lot ladder. Those configurations must not be blended. Keep the $50 specification as a separately versioned proposal; do not change the $30 baseline or its results.

## 6. Existing GitHub state at audit time

The repository already contains:
- SILENT_RAPID.ipynb — original notebook archive.
- scripts/recover_v16_2024.py and .github/workflows/v161-recovery.yml — GitHub-based BID/ASK recovery.
- docs/V16_1_DATA_RECOVERY.md — recovery instructions and acceptance criteria.
- src/silent_rapid/ — current research/backtest modules.
- docs/ — broker profile, data/cost assumptions, experiment reviews, forward-validation freeze and separate $50 Mode D specification.

The V16.1 workflow run observed during this audit was still in progress (run ID 50680461452). No recovery totals or artifact were available at audit time.

## 7. Execution order

1. Finish V16.1 recovery and inspect the full 262-weekday audit; distinguish inactive dates from missing or invalid downloads.
2. Recover the exact V16 notebook inputs and frozen F/G/H definitions from the notebook and its referenced result artifacts.
3. Port the original session builder and account simulator into standalone Python modules, with no Colab runtime variables.
4. Reproduce the original 161-date V16 baseline exactly before adding recovered data.
5. Re-run the frozen F/G/H candidates on newly recovered valid dates; keep original and expanded datasets/results separate.
6. Port V15.2 durability checks and V15.1 precision-timing logic without tuning on the sealed validation period.
7. Complete the $30 fixed-0.01 account simulator, including daily target lock, carry-forward equity, one-position limit, sequential trades, margin eligibility, stop-out, spread, commissions and slippage.
8. Only after reproducibility, run unseen-data, walk-forward, cost stress, Monte Carlo and forward-demo validation.
9. Consider ML/news research only after a repeatable causal predictive edge is demonstrated.

## 8. Acceptance rules

- No future-price information in signal generation.
- No silent omission of dates, failed trades, rejected entries or failed candidates.
- No mixing of separate account simulations.
- No resetting equity after missed days.
- No changing frozen strategy parameters during validation.
- Every metric must identify its data period, data coverage, execution assumptions and whether it is in-sample, out-of-sample or hindsight.
- A completed pipeline is not evidence of profitability. The target is not considered achieved until every required eligible day passes under the fixed $30 rules and independently verified execution assumptions.
- Research only: no live order execution is introduced by this roadmap.

This audit preserves the source plan while separating source-reported notebook claims from what has been reproduced in GitHub.
