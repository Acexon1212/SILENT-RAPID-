# BtcDana Standard MT5 XAU/USD execution profile — research only

## Confirmed research target

The intended account selected for SILENT RAPID is **BtcDana Standard MT5**. The user confirmed the account overview shows Standard, MetaTrader 5, USD account currency, Real account mode and 1:500 leverage. On 2026-12-20 the user also supplied the XAUUSD Rules screen values and trading/margin schedule. This profile records those user-visible settings alongside public specifications. It is a broker-specification reference, not a live quote calibration or proof of fills.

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

The account overview does not confirm the XAUUSD symbol's minimum volume, volume step, stop/freeze levels, current spread or execution quality. Leverage is not a fixed trading-cost input; margin must be calculated from the exact instrument specification and broker margin rules.

## XAUUSD contract values shown in the user's Rules screen

| Field | Displayed value |
|---|---:|
| Exchange | London Metal Exchange (LME) |
| Currency unit | USD (100 ounces) |
| Trading unit | Lot |
| Contract size | 100 |
| Minimum price fluctuation | 0.01 |
| Tick value | $1 per lot |
| Fee | $15.00/lot |
| Swap | $2/lot |
| Position end time | Positions can be held continuously |

The displayed tick value means a $0.01 price change is worth $1.00 gross at 1.00 lot, before costs. Thus, at 0.01 lot, a $0.01 move is $0.01 gross; a $1.00 move is $1.00 gross. The corresponding price-value multiplier is 100 USD per $1.00 price movement per 1.00 lot.

The fee help page explains that the $15/lot handling fee is charged once when opening a position, not again on close. The simulator therefore models it separately as an opening fee, not as a round-trip commission. For 0.01 lot, that is $0.15. Confirm the fee schedule remains the same for the user's exact account and symbol.

The Rules screen displays swap as $2/lot. Its charging interval, direction, and any triple-swap day are not specified in the supplied screen; do not assume a precise overnight accrual schedule until verified.

## Trading hours and margin multiplier schedule shown in the user's Rules screen

The displayed regular trading hours are:
- Monday to Thursday: 01:00–23:59 (GMT+2).
- Friday closes 15 minutes earlier.
- The broker notes that all trading times move back one hour during daylight-saving time.
- The Rules screen separately labels the margin-adjustment table in GMT+01:00.

The supplied margin schedule shows a **2.0× margin multiplier** during these GMT+01:00 windows:

| Day | Time window |
|---|---|
| Monday | 00:00–00:02 and 22:29–24:00 |
| Tuesday | 00:00–00:02 and 22:29–24:00 |
| Wednesday | 00:00–00:02 and 22:29–24:00 |
| Thursday | 00:00–00:02 and 22:29–24:00 |
| Friday | 00:00–00:02 and 22:15–24:00 |
| Saturday | 00:00–24:00 |
| Sunday | 00:00–24:00 |

These are broker-displayed margin adjustments, not trading signals or proof that quotes are executable throughout every minute. The app's trading-hours and margin table use different timezone labels (GMT+2 versus GMT+1); preserve those labels rather than silently converting or merging them. For Nigeria/WAT (GMT+1), the margin table is already expressed in WAT, while the regular-hours display is GMT+2 and must be converted carefully when used in local-time reports.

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
6. Whether the user's MT5 account contract values match the Rules screen and public page exactly.
7. Margin requirements and margin calculation rules as exposed by the user's server, including how the displayed 2.0× multiplier is applied.
8. Swap charging interval, long/short direction, and triple-swap handling.

## Data and backtest boundary

- The 2026-12-01 to 2026-12-02 Dukascopy dataset is cross-venue research data. It is **not BtcDana executable data**.
- Do not apply BtcDana's $100-per-price-unit contract multiplier and fee model to Dukascopy ticks and call the result broker-validated. A separate explicitly labelled assumption scenario may be used only for sensitivity analysis.
- Broker-specific replay requires BtcDana MT5 Bid/Ask ticks, exact symbol contract details, and measured execution costs.
- No strategy instructions are currently established by the dataset audit; the tick data alone cannot produce strategy profitability.
- Keep the $10 start, $50 WIN, $0 FAIL and otherwise UNRESOLVED daily challenge unchanged.
- Research only. No live order execution.

## Next calibration milestone

Obtain the user's BtcDana MT5 symbol specification and a short tick export from that account. Use these to validate the contract multiplier, volume constraints, spread distribution and slippage. Until then, all BtcDana-specific performance estimates must be marked **ASSUMPTION-BASED / NOT BROKER-VALIDATED**.
