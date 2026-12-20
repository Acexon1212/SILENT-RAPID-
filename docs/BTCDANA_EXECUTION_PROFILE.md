# BtcDana Standard MT5 XAU/USD execution profile — research only

## Confirmed research target

The intended account selected for SILENT RAPID is **BtcDana Standard MT5**. This profile records public specifications checked on 2026-12-20. It is a broker-specification reference, not a live quote calibration or proof of fills.

Official sources:
- [Standard XAUUSD contract page](https://www.btcdana.com/products/quotes/XAUUSD)
- [Account types and fees](https://www.btcdana.com/account-introduction/free)
- [Metals trading costs](https://www.btcdana.com/products/variety/3-19)
- [BtcDana fee explanation](https://btcdana.zendesk.com/hc/en-us/articles/360062007352-Understanding-Trading-Fees-on-BtcDana)
- [Opening handling-fee explanation](https://btcdana.zendesk.com/hc/en-us/articles/360062236551-Understanding-the-Handling-Fee-When-Opening-a-Position)
- [Instrument specifications](https://btcdana.zendesk.com/hc/en-us/articles/4575221992596-Trading-Instrument-Specifications)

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

## Spread is floating

BtcDana advertises floating spreads. A public website snapshot displayed a $0.22 XAUUSD spread, but that is only a momentary quote and must not be used as a constant or historical average. Replay must use observed Bid/Ask from the intended account feed.

## Not yet verified from the user's actual MT5 account

1. Exact MT5 server and symbol spelling.
2. Minimum lot, lot step, maximum lot, stop level and freeze level.
3. Actual spread distribution by session and during high-impact news.
4. Real order latency, slippage, requotes, rejected orders and stop execution.
5. Whether the user's MT5 account contract values match the public page exactly.
6. Account currency and margin requirements as exposed by the user's server.

## Data and backtest boundary

- The 2026-12-01 to 2026-12-02 Dukascopy dataset is cross-venue research data. It is **not BtcDana executable data**.
- Do not apply BtcDana's $100-per-price-unit contract multiplier and fee model to Dukascopy ticks and call the result broker-validated. A separate explicitly labelled assumption scenario may be used only for sensitivity analysis.
- Broker-specific replay requires BtcDana MT5 Bid/Ask ticks, exact symbol contract details, and measured execution costs.
- No strategy instructions are currently established by the dataset audit; the tick data alone cannot produce strategy profitability.
- Keep the $10 start, $50 WIN, $0 FAIL and otherwise UNRESOLVED daily challenge unchanged.
- Research only. No live order execution.

## Next calibration milestone

Obtain the user's BtcDana MT5 symbol specification and a short tick export from that account. Use these to validate the contract multiplier, volume constraints, spread distribution and slippage. Until then, all BtcDana-specific performance estimates must be marked **ASSUMPTION-BASED / NOT BROKER-VALIDATED**.
