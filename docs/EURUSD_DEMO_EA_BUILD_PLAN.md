# SILENT RAPID — TradeWill EURUSD Demo EA Preparation

**Base:** EURUSD research branch `eurusd-v1-research`  
**Working branch:** `demo-ea-preparation`  
**Broker target:** TradeWill MT5 demo, server `TradewillGlobal-Server`  
**Instrument:** EURUSD  
**Current release state:** preparation only; no EA deployed; no orders can be sent by the current project.

## Approved scope

The owner has approved development toward autonomous **demo-only** execution. This is not approval for live trading, paid hosting, account resets, or deployment to a broker account.

The existing XAUUSD research on `main` must remain unchanged. EURUSD code, assumptions, tests, and eventual EA remain isolated on the EURUSD development branch until reviewed.

## Laptop-dependent setup

A Windows MT5 desktop terminal is required for the initial native MQL5 EA installation, compilation, broker login, Strategy Tester work, and any MetaQuotes VPS migration. The user's Android MT5 app can monitor the account but cannot host a continuously running native Expert Advisor.

Without a laptop or a free broker-provided remote MT5 environment, the project can prepare and test source code but cannot run the native EA continuously from the Android phone alone.

## Build sequence

1. Preserve current EURUSD research modules and run their CI suite.
2. Implement an MQL5 EA for one exact symbol, EURUSD, with a hard allow-list for `TradewillGlobal-Server` and runtime rejection of every non-demo account.
3. Keep order submission disabled by default. Add a separate explicit arming input, and require all identity, quote, symbol-specification, margin, spread, and risk checks to pass before any demo order is considered.
4. Start with an experimental, unvalidated closed-candle M15 EMA20/EMA50 trend filter with RSI14 confirmation, ATR14 stop, and fixed reward/risk target. This is a test baseline, not a claimed profitable strategy.
5. Enforce one EA-owned position maximum, unique magic number, broker-minimum-volume risk rejection (never round risk up), max spread, max trades/day, daily loss lock, daily realized-profit lock, max holding time, and no overnight positions.
6. Persist and reconcile the daily ledger from broker deal history; include profit, swap, and commission. Use broker server-day boundaries and test restart/reconnection behavior.
7. Add duplicate-order protection, retcode validation, safe close handling, and a manual emergency disable.
8. Compile with MetaEditor on a Windows runner and run static/software tests. A successful compile does not validate fills, strategy profitability, or broker compatibility.
9. When a laptop is available, run MT5 Strategy Tester and then a human-supervised demo dry run. Only then consider enabling demo orders.
10. Do not deploy to a VPS or pay for hosting without separate explicit approval.

## Mandatory fail-closed checks

- MT5 account trade mode must equal DEMO.
- Server must exactly equal `TradewillGlobal-Server`.
- Expected demo login must match a locally configured value.
- Symbol must exactly match the verified TradeWill EURUSD symbol.
- Account currency, contract size, tick size/value, lot min/max/step, stops/freeze levels, filling mode, leverage, and margin must be read from the connected terminal; no public-broker or Gold assumptions may be reused.
- If minimum tradable volume exceeds the configured risk budget, reject the trade.
- If any quote, indicator, account property, history record, or margin calculation is missing or invalid, do not trade.
- Never manage positions with a different magic number or positions on another symbol.
- No martingale, loss recovery escalation, grid, averaging down, or forced daily target trades.

## Objective realism

The historical research objective of USD 30 net profit per valid trading day from a USD 10 starting balance is a 300% first-day return target. It is an experimental challenge, not a realistic expectation or promise. The EA must never force a trade to chase that target. Survival controls override the objective, and a no-trade day is recorded honestly.

## Deployment boundary

**Current state:** no demo order execution has been implemented or enabled by this preparation document.  
**Live trading:** prohibited.  
**Paid hosting:** not authorized.  
**Credentials:** never commit broker credentials to Git; do not paste them into chat. Use a secure local terminal or approved secret store only.

## Small-account risk feasibility gate

The starting balance of USD 10 makes broker minimum volume decisive. For illustration only, if the verified broker specification is the common 100,000-unit contract with 0.01 minimum lot, the pip value is about USD 0.10 per pip. A 1% risk budget on USD 10 is USD 0.10, so even a one-pip stop would consume the entire risk budget before spread, commission, slippage, and gaps. A normal wider stop would exceed it.

This is not a claim about TradeWill's actual contract or minimum lot; those values remain unverified until read from the logged-in terminal. The EA must refuse the trade whenever actual minimum volume and stop distance exceed the budget. It must not increase risk to make a trade possible. The USD 30 daily objective must never override this rule.
