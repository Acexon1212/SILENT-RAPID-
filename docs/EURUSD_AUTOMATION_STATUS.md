# EUR/USD Automation Status

## Current milestone: scheduled data watch only

The workflow `.github/workflows/eurusd-market-watch.yml` runs on weekdays every four hours and can also be started manually. GitHub-hosted runners execute it without the user's phone or computer being switched on.

The watcher downloads up to three (or manually selected 1–24) **completed UTC hours** of Dukascopy EUR/USD Bid/Ask tick data, decodes BI5, performs basic quote/timestamp checks, and uploads an auditable report and compressed source files as a workflow artifact.

### Strict boundaries

- This is **not** a trading bot and does not generate entries or trading signals.
- It does not connect to TradeWill, MT5, MetaApi, or any broker account.
- It cannot place, modify, or close orders.
- The TradeWill demo server `TradewillGlobal-Server` is recorded as the intended future target only; no account credentials are required or accepted by this workflow.
- Dukascopy is independent-market proxy data. It is not TradeWill's executable quote stream and must not be represented as broker-equivalent.
- A missing hour (for example, a weekend or unavailable source hour) is recorded as missing data, not as a zero-price observation or a trading result.
- Artifacts are temporary workflow outputs with 30-day retention. This does not yet provide a permanent archive or cross-run account ledger.

## Demo EA preparation (approved; read-only monitor added)

A separate preparation branch `demo-ea-preparation` records the approved direction for a TradeWill MT5 EURUSD demo Expert Advisor. The detailed build and safety gates are in [EURUSD_DEMO_EA_BUILD_PLAN.md](EURUSD_DEMO_EA_BUILD_PLAN.md).

A first MQL5 read-only monitor, `mt5/SilentRapidEURUSDSignalMonitor.mq5`, checks the exact allow-listed server and DEMO account mode, reads closed M15 EMA/RSI/ATR values, and displays conditional entry/SL/TP reference levels. It has no order submission, modification, or close calls. MetaEditor reported zero compilation errors on the initial compile; the first workflow was marked failed because the pipeline incorrectly treated MetaEditor's nonzero process exit code as a compile failure. The workflow was corrected to validate the generated EX5 file and the source version format was corrected; the corrected run is pending.

A pure-Python pre-trade guard, `src/silent_rapid/eurusd/execution_guard.py`, now rejects non-demo identity, server/login/symbol/currency mismatches, disconnected terminals, disabled algo permissions, invalid broker symbol specifications, too-tight stops, insufficient margin headroom, and any position where broker minimum volume would exceed the risk budget. New unit tests cover these rejection paths. This module is not yet wired to MQL5 order execution.

This approval is limited to development for demo use. No order-submission code is enabled, no credentials are stored, no paid hosting is authorized, and live trading remains prohibited. Initial native EA installation and MT5 Strategy Tester work will require access to a Windows MT5 desktop terminal. Android MT5 can monitor but cannot host the EA continuously.

## Next gates

1. Confirm scheduled workflow execution and review its first report.
2. Add persistent, resumable EURUSD archive manifests and robust BI5/data-quality validation.
3. Build causal feature extraction and a signal-free baseline report from validated data.
4. Verify TradeWill demo symbol contract, tick value, volume limits, margin and actual spread/commission from the MT5 account.
5. Investigate a supported cloud MT5 bridge and its costs. Do not add broker credentials or order code before the user explicitly approves a separate demo-execution milestone.
6. Build and compile the demo EA with order submission disabled by default; validate all fail-closed identity and risk controls.
7. When a Windows MT5 terminal is available, verify the actual TradeWill demo symbol/account specifications, run Strategy Tester, then conduct a supervised demo dry run before enabling demo orders.

## Execution status

**DEMO ORDER EXECUTION: NOT IMPLEMENTED**  
**LIVE EXECUTION: PROHIBITED / NOT IMPLEMENTED**  
**CURRENT AUTOMATION: SCHEDULED MARKET-DATA COLLECTION AND INTEGRITY CHECKS ONLY**
