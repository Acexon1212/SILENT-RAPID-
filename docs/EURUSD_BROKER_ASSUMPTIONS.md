# EUR/USD Broker Assumptions and Evidence Register

**Current broker target:** TradeWill Global Limited  
**Platform:** MetaTrader 5  
**Demo server reported by user:** `TradewillGlobal-Server`  
**Instrument:** EURUSD (visible in the user's MT5 Quotes list)  
**Account currency / leverage / contract settings:** NOT YET VERIFIED  
**Status:** MT5 login route identified; account-specific trading specifications and cloud API compatibility remain unverified.

## Verified from the user's MT5 setup

- The user has logged into a TradeWill demo account through the MetaTrader 5 Android application.
- The server shown by the user is `TradewillGlobal-Server`.
- EURUSD is visible in Quotes.
- No login number, password, investor password, or other credential is stored in this repository.

## What remains to be read from the actual demo terminal

| Specification | Status | Required evidence |
|---|---|---|
| Exact MT5 symbol name | Partially verified | Symbol details in MT5; may differ from display label |
| Account currency | Unknown | Account details |
| Contract size | Unknown | Symbol Specification |
| Tick size / tick value | Unknown | Symbol Specification and MT5 calculation |
| Minimum / maximum volume | Unknown | Symbol Specification |
| Volume step | Unknown | Symbol Specification |
| Leverage | Unknown | Account details |
| Margin calculation | Unknown | MT5 OrderCalcMargin on a desktop terminal or verified API |
| Commission | Unknown | Demo deal history / broker rules |
| Spread distribution | Unknown | Time-stamped TradeWill Bid/Ask samples across sessions |
| Stop-out level | Unknown | Account details / broker terms |
| Execution and filling modes | Unknown | MT5 symbol properties |
| Trading hours / rollover | Unknown | Broker instrument specification |

No generic FX contract size, leverage, commission, margin or stop-out assumption may be labelled TradeWill-confirmed until it is read from this account.

## Automation connection findings

TradeWill's help centre documents logging into MT5 on Android and PC and identifies the server as `TradewillGlobal-Server`. The standard MetaQuotes Python package requires an installed and running desktop MT5 terminal; the Android app itself is not a Python execution host.

MetaApi documents a cloud REST/WebSocket API for MT4/MT5 accounts and says it supports demo accounts, but its regular subscription is listed at USD 30/month with a 7-day trial and additional API usage billing. This is not a zero-cost 24/7 solution. Do not create a paid subscription or enter credentials without explicit user approval.

Current project policy: free-first research and data collection. No broker credentials, order placement, modification or closing code is enabled.

## Important separation from legacy BTCDana research

Earlier EURUSD calculations used public BTCDana instrument and fee information as scenario assumptions. Those figures do **not** describe the user's TradeWill account and must not be reused as TradeWill specifications. Any BTCDana scenario must remain separately labelled as a legacy, non-applicable comparison.

## Evidence

- TradeWill MT5 login instructions: https://tradewillpro.zendesk.com/hc/en-us/articles/35728237187604-How-to-Log-In-to-MetaTrader-5-MT5
- MetaApi MT4/MT5 cloud API documentation: https://metaapi.cloud/docs/client/
- MetaApi current subscription information: https://metaapi.cloud/

## Release gate

Before any demo order execution can be implemented:
1. Obtain account-specific symbol and trading properties from the actual TradeWill demo.
2. Validate read-only account connectivity through an approved bridge.
3. Prove demo-only account/server identity at runtime and reject live accounts.
4. Add strict lot, exposure, loss, position-count, session-end and emergency-stop controls.
5. Run integration tests and a human-reviewed demo-only dry run.
6. Obtain explicit user approval for the separate demo-order execution milestone.

Live execution remains prohibited.
