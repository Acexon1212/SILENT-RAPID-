# EUR/USD Broker Assumptions and Evidence Register

**Broker reference:** BTCDana / Dana Global Limited  
**Instrument:** EURUSD (public instrument page; exact MT5 symbol/account mapping still to verify)  
**Account currency / type:** not supplied; account-specific terms remain unverified  
**Status:** PARTIALLY VERIFIED FROM PUBLIC BROKER PAGES — not yet a broker-terminal validation

## Published EURUSD specifications

| Specification | Published value | Evidence / limitation |
|---|---:|---|
| Contract size | 100,000 | EURUSD instrument page and current instrument-specification help article |
| Minimum price fluctuation | 0.00001 | Public instrument page / help article |
| Tick value | $1 per tick per 1.00 lot, as shown in help table | Confirm exact MT5 symbol calculation |
| Published leverage | 1:500 | Help article; broker can change leverage and account-specific limits |
| Commission / opening handling fee | $15 per lot | Help centre says charged when opening; confirm exact account type and current fee display |
| Swap | Approximately $2 per lot | Public instrument page; overnight positions are disabled in this research |
| Stop-out | 10% of used margin | Help-centre stop-out guide; confirm current account applicability |
| Trading hours | 23:00–23:00 GMT+2 | Public EURUSD instrument page; reconcile daylight/maintenance schedule |
| Minimum / maximum lot | Unknown | Exact MT5 symbol specification required |
| Lot increment | Unknown | Exact MT5 symbol specification required |
| Account currency | Unknown | User account details / terminal required |
| Spread distribution | Unknown | A single live quote is not a distribution; collect timestamped broker Bid/Ask samples |
| Margin currency / native margin | USD conversion may apply | Use MT5 OrderCalcMargin; public formula is indicative only |
| Execution / filling restrictions | Unknown | MT5 symbol properties and current broker terms |
| News restrictions / dynamic margin | Unknown | Current account terms and terminal evidence |

## Important cost interpretation

The broker help article describes a $15-per-lot opening handling fee (pro-rated by lot size), not a fee charged on both entry and exit. In the scenario engine this should be represented as one total per-trade fee, not doubled as a per-side commission. Confirm this against the selected account's live Rules panel before treating it as final.

A public product-page quote snapshot showed EURUSD bid/ask 1.06656 / 1.06677 (2.1 pips). This is one observation only, not a typical, minimum or historical spread. The research must use timestamped Bid/Ask observations and report spread by session and volatility regime.

## $10 account margin illustration

Using the published 100,000 contract size, indicative formula and EURUSD price around 1.0667:

- 0.01 lot at 1:500 requires approximately USD 2.13 margin, before the opening fee.
- On the simplified published formula, a USD 10 balance appears sufficient for 0.01 lot margin plus the published $0.15 opening fee.
- This is not a broker-terminal affordability confirmation: account minimum lot, account-specific leverage, margin conversion, any additional reserve requirements and MT5 OrderCalcMargin remain to be checked.

## Evidence URLs

- EURUSD instrument page: https://www.btcdana.com/products/quotes/EURUSD
- Instrument specification table: https://btcdana.zendesk.com/hc/en-us/articles/4575221992596-Trading-Instrument-Specifications
- Trading fees / opening fee: https://btcdana.zendesk.com/hc/en-us/articles/360062007352-Understanding-Trading-Fees-on-BtcDana
- Stop-out guide: https://btcdana.zendesk.com/hc/en-us/articles/360061587132--11-BtcDana-Stop-Out-Guide-When-Trades-Are-Automatically-Closed

## Scenario arithmetic (not broker-terminal validation)

For a standard 100,000-unit EUR/USD contract and USD-quoted pip:
- pip value = lots × 100000 × 0.0001 USD;
- scenario pip value = USD 10 per 1.00 lot, USD 0.10 per 0.01 lot;
- indicative margin = lots × 100000 × EURUSD price / leverage.

Use MT5 OrderCalcProfit and OrderCalcMargin when terminal access is available. Dukascopy is independent-market data, not BTCDana execution data. Do not promote any broker-valid result until the account's exact symbol properties and Rules panel are captured.
