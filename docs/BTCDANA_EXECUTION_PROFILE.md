# BtcDana Standard MT5 XAU/USD execution profile — research only

## Confirmed research target

The intended account selected for SILENT RAPID is **BtcDana Standard MT5**. The user confirmed the account overview shows Standard, MetaTrader 5, USD account currency, Real account mode and 1:500 leverage. This profile records public specifications checked on 2026-12-20 alongside those user-confirmed account fields. It is a broker-specification reference, not a live quote calibration or proof of fills.

Official sources:
- [Standard XAUUSD contract page](https://www.btcdana.com/products/quotes/XAUUSD)
- [Account types and fees](https://www.btcdana.com/account-introduction/free)
- [Metals trading costs](https://www.btcdana.com/products/variety/3-19)
- [BtcDana fee explanation](https://btcdana.zendesk.com/hc/en-us/articles/360062007352-Understanding-Trading-Fees-on-BtcDana)
- [Opening handling-fee explanation](https://btcdana.zendesk.com/hc/en-us/articles/360062236551-Understanding-the-Handling-Fee-When-Opening-a-Position)
- [Instrument specifications](https://btcdana.zendesk.com/hc/en-us/articles/4575221992596-Trading-Instrument-Specifications)

## User-confirmed account overview

| Field | Value | Evidence |
|---|---|---|
| Account type | Standard | User's account overview |
| Trading terminal | MetaTrader 5 | User's account overview |
| Account currency | USD | User's account overview |
| Account mode | Real | User's account overview |
| Leverage | 1:500 | User's account overview |

The account overview does not confirm the XAUUSD symbol's contract size, tick value, minimum volume, volume step, stop/freeze levels, current spread or execution quality. Leverage is not a fixed trading-cost input; margin must be calculated from the exact instrument specification and broker margin rules.

## Published XAUUSD contract values

| Field | Standard XAUUSD |
|---|---:|
| Contract size | 100 oz per lot |
| Minimum price fluctuation | $0.01 |
| P/L per $0.01 move at 1.00 lot | $1.00 |
| P/L per $1.00 price move at 1.00 lot | $100 |
| Published Standard account admin fee | $15 per lot |
| Fee timing | Charged when opening a position |
| Swap | $2 per lot per night after 7-day swap-free period |

For this contract, the backtest's price-value multiplier is **100 USD per $1.00 price movement per 1.00 lot**, subject to confirmation in the exact MT5 symbol specification. At 0.01 lot, a $1.00 gold-price move is $1.00 gross before costs; a $0.01 move is $0.01 gross.

The fee help page gives an example: 0.01 lot × $15/lot = $0.15 opening fee. It states the fee is charged on opening and not again on closing. Therefore the simulator must not treat the $15/lot as a fee on both sides. The code now supports `opening_fee_per_lot` separately from any true round-trip commission.

## Volume and account funding constraints

- BtcDana's help centre says the minimum lot size is **0.01 lot**. Confirm that XAUUSD Standard MT5 uses the same minimum and volume step on the user's server.
- BtcDana's MT5 download FAQ says a **$50 minimum deposit** is required for a Standard MT5 account. Its account-introduction page separately displays a $3 minimum for Standard Account, without clearly reconciling the MT5-specific FAQ. Treat the actual requirement as **CONFLICTING PUBLIC INFORMATION / VERIFY IN ACCOUNT** before funding.
- A $10-to-$50 challenge can still be researched in simulation, but a $10 starting balance may not satisfy the broker's account-opening or margin requirements.

## Spread is floating

BtcDana advertises floating spreads. A public website snapshot displayed a $0.22 XAUUSD spread, but that is only a momentary quote and must not be used as a constant or historical average. Replay must use observed Bid/Ask from the intended account feed.

## Not yet verified from the user's actual MT5 account

1. Exact MT5 server and symbol spelling.
2. Whether 0.01 is the actual minimum lot and the exact volume step, maximum lot, stop level and freeze level for this server.
3. Which published minimum-deposit requirement applies to the user's region and account registration.
4. Actual spread distribution by session and during high-impact news.
5. Real order latency, slippage, requotes, rejected orders and stop execution.
6. Whether the user's MT5 account contract values match the public page exactly.
7. Margin requirements and margin calculation rules as exposed by the user's server.

## Data and backtest boundary

- The 2026-12-01 to 2026-12-02 Dukascopy dataset is cross-venue research data. It is **not BtcDana executable data**.
- Do not apply BtcDana's $100-per-price-unit contract multiplier and fee model to Dukascopy ticks and call the result broker-validated. A separate explicitly labelled assumption scenario may be used only for sensitivity analysis.
- Broker-specific replay requires BtcDana MT5 Bid/Ask ticks, exact symbol contract details, and measured execution costs.
- No strategy instructions are currently established by the dataset audit; the tick data alone cannot produce strategy profitability.
- Keep the $10 start, $50 WIN, $0 FAIL and otherwise UNRESOLVED daily challenge unchanged.
- Research only. No live order execution.

## Next calibration milestone

Obtain the user's BtcDana MT5 symbol specification and a short tick export from that account. Use these to validate the contract multiplier, volume constraints, spread distribution and slippage. Until then, all BtcDana-specific performance estimates must be marked **ASSUMPTION-BASED / NOT BROKER-VALIDATED**.
