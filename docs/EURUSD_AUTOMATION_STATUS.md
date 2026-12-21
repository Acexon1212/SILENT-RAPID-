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

## Next gates

1. Confirm scheduled workflow execution and review its first report.
2. Add persistent, resumable EURUSD archive manifests and robust BI5/data-quality validation.
3. Build causal feature extraction and a signal-free baseline report from validated data.
4. Verify TradeWill demo symbol contract, tick value, volume limits, margin and actual spread/commission from the MT5 account.
5. Investigate a supported cloud MT5 bridge and its costs. Do not add broker credentials or order code before the user explicitly approves a separate demo-execution milestone.
6. Only after read-only demo connectivity and risk controls are verified should demo-order execution be considered.

## Execution status

**DEMO ORDER EXECUTION: NOT IMPLEMENTED**  
**LIVE EXECUTION: PROHIBITED / NOT IMPLEMENTED**  
**CURRENT AUTOMATION: SCHEDULED MARKET-DATA COLLECTION AND INTEGRITY CHECKS ONLY**
