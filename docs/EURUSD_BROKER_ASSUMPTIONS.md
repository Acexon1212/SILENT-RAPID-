# EUR/USD Broker Assumptions and Evidence Register

**Broker reference:** BTCDana  
**Instrument:** exact EUR/USD symbol name not yet confirmed  
**Account currency / type / leverage:** require current account-specific evidence  
**Status:** UNVERIFIED — do not call calculations broker-validated

| Specification | Current value | Status / required evidence |
|---|---:|---|
| Contract size | 100,000 units in standard-contract scenario | Convention only; verify broker |
| Pip size | 0.0001 | Standard EUR/USD price convention; verify symbol digits |
| Tick size / tick value | Unknown | Exact MT5 symbol specification |
| Minimum / maximum lot | Unknown | Exact MT5 symbol specification |
| Lot increment | Unknown | Exact MT5 symbol specification |
| Commission | Unknown | Current BTCDana EUR/USD fee schedule |
| Typical / exceptional spread | Unknown | Historical broker Bid/Ask sample, distribution by session |
| Leverage | 1:500 primary simulation | User-specified research scenario; broker availability unverified |
| 1:100, 1:200, 1:1000, 1:2000 | Scenario comparisons | Not assertions of availability |
| Margin currency / formula | Unknown | MT5 OrderCalcMargin + broker rules |
| Stop-out / margin call | Unknown | Account and symbol terms |
| Trading hours / server timezone | Unknown | Official instrument schedule |
| Execution / filling restrictions | Unknown | MT5 symbol properties and broker terms |
| News restrictions | Unknown | Current broker terms |
| Dynamic margin | Unknown | Official terms / platform diagnostics |

## Explicit mathematical scenarios
For a standard 100,000-unit EUR/USD contract and USD-quoted pip:
- pip value = lots × 100000 × 0.0001 USD;
- scenario pip value = USD 10 per 1.00 lot, USD 0.10 per 0.01 lot;
- approximate margin = lots × 100000 × EURUSD price / leverage.

These are arithmetic scenario formulas, not a substitute for broker-native calculations. The actual account currency, contract size, margin conversion, dynamic margin and broker calculations must be checked. Use MT5 OrderCalcProfit and OrderCalcMargin when terminal access is available. Dukascopy is independent-market data, not BTCDana execution data.
