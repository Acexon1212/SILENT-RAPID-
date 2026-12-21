# XAUUSD demo automation preparation

**Branch:** `xauusd-demo-preparation`  
**Base:** `main` (Gold research baseline)  
**Status:** read-only EA preparation; no order execution.

## Scope

This branch returns the active development focus to XAUUSD while keeping the EURUSD work isolated on `eurusd-v1-research` and `demo-ea-preparation`. The existing XAUUSD research, datasets, strategy freeze and broker notes on `main` are preserved.

The new `SilentRapidXAUUSDSignalMonitor.mq5` is a read-only M15 monitor using closed-bar EMA20/EMA50 crossover, RSI14 confirmation and ATR14-based conditional levels. It displays Entry, SL, TP1 (1R) and TP2 (2R). It is an experimental signal monitor, not a validated profitable strategy and not an automated trader.

Hard checks in the monitor:
- Exact server allow-list: `TradewillGlobal-Server`.
- Account must report `ACCOUNT_TRADE_MODE_DEMO`.
- Exact symbol input is `XAUUSD`; if TradeWill uses a suffix (for example `XAUUSD.`), initialization fails until the exact symbol is deliberately reviewed and updated.
- Closed bars are used for indicator confirmation; the current quote is used only as a provisional entry reference.
- Spread ceiling defaults to $0.80 as a provisional research assumption, not a verified TradeWill limit.
- No order submission, modification or close operations exist in this source.

## Broker assumptions and unresolved calibration

The BtcDana Standard XAUUSD profile is only a reference for TradeWill, based on the user's statement that specifications are the same. It is not independently verified against TradeWill's live MT5 symbol properties.

Provisional BtcDana values recorded in the research:
- Contract size: 100 oz per 1.00 lot.
- Minimum volume: 0.01 lot; volume step: 0.01.
- Rules-page price fluctuation: $0.01; tick value: $1 per 1.00 lot.
- Opening handling fee: $15 per 1.00 lot.
- Swap shown: -$2 long and -$2 short, with accrual details unresolved.
- Leverage setting previously reported: 1:500.

There is a material conflict in the earlier broker evidence: the MT5 Specification screen displayed tick size 0.00 and tick value 0, while the Rules page showed $0.01 and $1 per lot. Do not silently resolve this conflict. The read-only script `mt5/InspectXauUsdSpecification.mq5` is adapted on this branch to refuse execution unless the connected terminal is exactly `TradewillGlobal-Server`, the account mode is DEMO, the account currency is USD, and the chart symbol is exactly `XAUUSD`. It queries actual terminal properties and hypothetical `OrderCalcProfit` / `OrderCalcMargin` values. It does not read, print or require the account login/password.

### Small-account affordability gate

At $10 equity, 1% risk is $0.10. If the $15/lot fee is charged once on opening and the minimum lot is 0.01, the fee alone is $0.15. Under that assumption the 1% risk budget is impossible to satisfy at minimum volume, even before spread, stop loss or slippage. The eventual execution engine must reject the trade; it must never raise the risk percentage, round volume up, or omit costs to force an entry.

The $30 daily target is an aspiration only. It cannot override risk, margin, data-quality or account-survival gates.

## Next gates (in order)

1. Compile both read-only MQL5 files with the Windows MetaEditor workflow in this branch.
2. When desktop MT5 is available, log in to the TradeWill demo terminal, open the exact XAUUSD chart, run `InspectXauUsdSpecification.mq5`, and capture its Experts output. The script blocks itself on a different server, account mode, currency or symbol. Do not share account login details.
3. Resolve exact symbol name, tick size/value, contract size, min volume/step, fee basis, spread, swap, margin and stop/freeze levels from TradeWill.
4. Reconcile `OrderCalcProfit` with the broker Rules-page economics. A zero tick value is never interpreted as zero risk.
5. Backtest only against the frozen research protocol and unseen future data; keep seen samples labelled as development/smoke-test data.
6. Only after broker calibration and backtest review design a separate demo execution EA with persistent daily controls, broker-aware sizing, margin checks, one-position limit, trade-result verification and a hard live-account prohibition.
7. Supervised demo dry-run before any unattended demo execution is enabled.

## Safety status

- Current code is read-only.
- No trades have been sent.
- No account credentials are stored in the repository.
- No paid hosting or VPS has been provisioned.
- Do not merge this branch or enable execution without explicit user approval.


## Current engineering checks

The full Python research suite and the added read-only safety tests passed on commit `6491d9e451e355fd4cdc5cad063106aa513fbb72`. Both MQL5 files compiled on Windows MetaEditor with 0 errors and 0 warnings on commit `25fb33584a3adcafd1d7c15c3e5a419f32dc665a`, and the workflow confirmed both EX5 outputs. The branch-specific diagnostic was hardened to require TradeWill DEMO identity before reading symbol properties. The compile workflow cancels superseded runs on the same ref to avoid redundant Windows installs.

## Phone-accessible broker calibration route

A manual GitHub Actions workflow, `.github/workflows/tradewill-xauusd-demo-probe.yml`, runs `scripts/mt5_xauusd_demo_probe.py` on a temporary Windows runner. GitHub requires a `workflow_dispatch` workflow to exist on the repository's default branch before it can be manually dispatched, so this workflow becomes runnable from the Actions UI only after PR #3 is reviewed and merged. It remains draft and is not merged automatically. This can obtain the broker's actual XAUUSD symbol properties without a personal laptop, provided the user adds the three repository Actions secrets `MT5_LOGIN`, `MT5_PASSWORD`, and `MT5_SERVER` themselves. The required server secret is exactly `TradewillGlobal-Server`.

The workflow is manual-dispatch only. The script refuses non-demo accounts, a mismatched login/server, non-USD currency, or a missing exact `XAUUSD` symbol. It prints contract/tick/volume/stop/freeze/swap/execution properties and current Bid/Ask, and runs hypothetical `order_calc_profit` and `order_calc_margin` calculations at the broker minimum volume. It contains no order submission call. Fee and slippage values in its affordability calculation remain labelled assumptions, not verified TradeWill costs.

To use it from a phone:
1. In GitHub repository Settings -> Secrets and variables -> Actions, add `MT5_LOGIN`, `MT5_PASSWORD`, and `MT5_SERVER` as repository secrets. Set the server secret to `TradewillGlobal-Server`.
2. Never paste the password into ChatGPT, an issue, a commit, or a workflow input.
3. Open the Actions tab, select **TradeWill XAUUSD demo read-only specification probe**, and choose **Run workflow** on `xauusd-demo-preparation`.
4. Open the completed run and inspect its log for the JSON report. Share the report only after removing any identifying information (the script does not intentionally print the account login).

The probe is a one-time read-only calibration step; it is not a 24/7 bot and does not enable execution.


## Cost-aware affordability gate (research-only)

Added `src/silent_rapid/xauusd/affordability.py` and focused tests. The function estimates stop exposure using verified tick size and loss tick value, then adds a caller-supplied per-lot commission reserve, spread and slippage allowances. It floors volume to the broker step and rejects when the result is below the broker minimum; it never rounds up to the minimum lot. The commission field is intentionally named an estimate: do not assume the BtcDana $15/lot opening charge is TradeWill's final fee basis, and do not treat it as round-turn unless the broker confirms that. The live TradeWill fee schedule, symbol contract/tick values and exact symbol name remain unverified. This Python module is not connected to any MQL5 order API and cannot place trades.

The latest corrected research-test workflow passed on commit `93e59e2a7a778a679e7215545ef306da5e69bc55` (157 tests). Subsequent commission-field naming/documentation edits are being revalidated. The XAUUSD MQL5 compile workflow is also being checked on the latest branch revision.


## Daily entry controls (policy layer only)

Added `src/silent_rapid/xauusd/daily_controls.py` with unit tests. It blocks new entries unless the exact TradeWill demo server, DEMO account, exact XAUUSD symbol, connected terminal and enabled algorithmic trading are confirmed. It enforces one open position maximum, a configurable trades-per-day cap, a daily equity-loss stop measured against fixed starting equity, and a realized-net daily profit stop. This is pure Python policy logic: no durable ledger, broker-time rollover, MT5 integration, open-position management or order execution is implemented yet. The caller must eventually persist and recover the broker-day ledger safely; the module must not be mistaken for an operational EA.

Latest research test workflow passed on commit `2e71d23de84ed8c4c06e1c5da8be7fc33f25a505`. The MQL5 compile workflow is still spending time in the MetaTrader installation step; no new compile result is claimed for this revision.


## Persistent daily ledger (local policy infrastructure)

Added `src/silent_rapid/xauusd/daily_ledger.py` and `tests/test_xauusd_daily_ledger.py`. The ledger stores the broker-server day, approved server, XAUUSD symbol, account-login binding, fixed starting equity, realized net result, trade count and processed closed-trade identifiers. Writes use a temporary file, flush/fsync and atomic replacement. Duplicate completed-trade identifiers are ignored, preventing a replay from counting the same closed trade twice. Loads reject missing, corrupt, unsupported-schema, stale-day and wrong-account files; the code does not silently create a fresh ledger after a mismatch.

This is deliberately a single-writer Python persistence component. It is not a multi-process lock, not an MT5 integration, and not yet the authoritative broker ledger. The future EA must reconcile broker history and positions on startup and use broker-server date; any missing or inconsistent state must block new entries. Day rollover must be an explicit reconciliation step, not an automatic reset.

Research tests and Ruff passed on commit `b6e26bec1e78e814510d842cbd1e74d4a68cb019`. MQL5 compile status remains separate and must be checked from its own workflow.
