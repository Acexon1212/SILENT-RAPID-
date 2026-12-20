# BtcDana Standard MT5 XAU/USD execution profile — research only

## Confirmed research target

The intended account is BtcDana Standard MT5. The user confirmed Standard, MetaTrader 5, USD account currency, Real account mode and 1:500 leverage. The user has supplied both the XAUUSD Rules screen and MT5 symbol Specification values. This profile records those settings; it is not live quote calibration or proof of fills.

Official broker sources:
- https://www.btcdana.com/products/quotes/XAUUSD
- https://www.btcdana.com/account-introduction/free
- https://www.btcdana.com/products/variety/3-19
- https://btcdana.zendesk.com/hc/en-us/articles/360062007352-Understanding-Trading-Fees-on-BtcDana
- https://btcdana.zendesk.com/hc/en-us/articles/360062236551-Understanding-the-Handling-Fee-When-Opening-a-Position
- https://btcdana.zendesk.com/hc/en-us/articles/4575221992596-Trading-Instrument-Specifications

## User-confirmed account overview

| Field | Value |
|---|---|
| Account type | Standard |
| Trading terminal | MetaTrader 5 |
| Account currency | USD |
| Account mode | Real |
| Leverage | 1:500 |

## User-provided MT5 XAUUSD symbol specification

| Field | Value |
|---|---:|
| Stop level | 0 |
| Tick size | 0.00 (as displayed; underlying precision unresolved) |
| Tick value | 0 (as displayed; conflicts with Rules screen) |
| Trade permissions | Full access |
| Chart mode | By Bid price |
| Execution | Market Execution |
| GTC mode | Good till cancelled |
| Fill policy | Fill or Kill |
| Expiration | All |
| Orders | All |
| Minimum volume | 0.01 lot |
| Maximum volume | 100 lots |
| Volume step | 0.01 lot |
| Swap type | USD |
| Swap long | -2 |
| Swap short | -2 |

**Important discrepancy:** MT5 Specification displays Tick size 0.00 and Tick value 0, while the broker's XAUUSD Rules screen states minimum price fluctuation 0.01 and tick value $1 per lot. Do not silently choose one value. Treat the Rules-screen contract economics as provisional, and flag the MT5 zero values for verification against MT5 symbol properties/API output. A zero tick value must never be interpreted as zero financial risk or zero P/L.

The specification confirms 0.01 minimum volume, 100 maximum volume, 0.01 volume step, stop level 0, Market Execution and Fill-or-Kill. No freeze level was supplied. Stop level 0 does not guarantee every stop distance will be accepted under all market conditions.

## XAUUSD contract values shown in Rules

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

Under the Rules-screen values, a $0.01 price change is worth $1 gross at 1.00 lot. At 0.01 lot, a $0.01 move is $0.01 gross and a $1.00 move is $1.00 gross. The implied multiplier is 100 USD per $1.00 price movement per 1.00 lot. This remains provisional until the Tick size/Tick value discrepancy is resolved.

The $15/lot handling fee is charged once on opening, not again on close. Model separately as an opening fee: 0.01 lot incurs $0.15. MT5 Specification reports swap type USD, swap long -2 and swap short -2. Both directions therefore show negative swap values. Exact accrual interval, calculation convention and triple-swap day were not supplied; verify before overnight modelling. Intraday-only tests should not accrue swap unless positions cross the applicable rollover.

## Trading hours and margin multiplier schedule

Regular hours shown: Monday to Thursday 01:00–23:59 GMT+2; Friday closes 15 minutes earlier. Broker notes times move back one hour during daylight-saving time. The margin table is separately labelled GMT+01:00.

| Day | 2.0x margin window (GMT+01:00) |
|---|---|
| Monday | 00:00–00:02 and 22:29–24:00 |
| Tuesday | 00:00–00:02 and 22:29–24:00 |
| Wednesday | 00:00–00:02 and 22:29–24:00 |
| Thursday | 00:00–00:02 and 22:29–24:00 |
| Friday | 00:00–00:02 and 22:15–24:00 |
| Saturday | 00:00–24:00 |
| Sunday | 00:00–24:00 |

These are margin adjustments, not signals or proof of executable quotes. Preserve the different timezone labels. Nigeria/WAT is GMT+1, so the margin table is already in WAT; convert regular hours from GMT+2 carefully.

## Read-only MT5 diagnostic

A read-only MQL5 script is in `mt5/InspectXauUsdSpecification.mq5` (updated with a 1% risk check). It prints the exact symbol's Digits, Point, tick size, tick value, separate profit/loss tick values, contract size, calculation mode, volume limits/step, stop/freeze levels, execution/filling modes, swap properties and current Bid/Ask. It uses `OrderCalcProfit` to estimate BUY and SELL stop losses at the broker's actual minimum volume, including configurable adverse entry/exit slippage allowances and the supplied opening-fee/commission assumptions. It compares the total estimated risk with the configured 1% budget and prints `WITHIN_BUDGET` or `REJECT`. It also prints a one-lot gross stop-loss reference and uses `OrderCalcMargin` to estimate minimum-lot margin. The script contains no order-send, modify or close function and does not place a trade.

How to run when desktop MT5 is available:
1. Open MetaEditor from the same BtcDana MT5 terminal.
2. Open `mt5/InspectXauUsdSpecification.mq5` from the repository and compile it. Confirm MetaEditor reports 0 errors; do not run an older local copy.
3. In MT5, open the exact XAUUSD symbol chart from the BtcDana account and run the script on that chart.
4. Keep the defaults for the first diagnostic: $2.00 stop distance, $0.02 adverse slippage per side, $15 opening fee per lot, $10 starting equity and 1% risk. The $15 fee is an assumption from the previously supplied broker fee screen; confirm it against the account's current fee schedule.
5. Open the **Experts** tab and copy the lines between `SILENT RAPID READ-ONLY SYMBOL DIAGNOSTIC` and `END DIAGNOSTIC` back here. Do not share account identifiers or login details.

The script reads live symbol properties and uses a hypothetical calculation only. It is not a trade, and it does not prove execution costs or future fills. If the script still returns zero tick values, compare its `OrderCalcProfit` outputs and `CalculationMode` with the Rules-page values; retain the discrepancy as unresolved if they disagree. MQL5 documents tick size, tick value, separate profit/loss tick values and contract size as distinct symbol properties, and `OrderCalcProfit` as the hypothetical account-currency P/L calculator:
- https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants
- https://www.mql5.com/en/docs/trading/ordercalcprofit

## Cost model and unresolved details

- Public Standard XAUUSD fee: $15/lot once on opening (0.01 lot = $0.15).
- Spread floats; measure from BtcDana Bid/Ask ticks. A public $0.22 snapshot is not a fixed or average spread.
- Swap is USD, -2 long and -2 short; accrual timing and triple-swap treatment remain unknown.
- Exact MT5 symbol spelling and server name remain unrecorded.
- Tick size 0.00 / Tick value 0 conflict with Rules-screen 0.01 / $1-per-lot. Resolve before broker-valid P/L conversion.
- Margin calculation and application of 2x multiplier need verification.
- Actual spread distribution, latency, slippage, requotes, rejections and stop execution are not measured.
- Public minimum-deposit information conflicts ($50 MT5 FAQ versus $3 Standard account page). A simulated $10 challenge does not prove $10 can fund or safely margin a real account.

## Data and backtest boundary

- The Dec 1–2, 2026 Dukascopy dataset is cross-venue research data, not BtcDana executable data.
- Do not label Dukascopy replay broker-validated. Assumption-based sensitivity scenarios must be labelled clearly.
- Broker-specific replay requires BtcDana MT5 Bid/Ask ticks, resolved contract values and measured execution costs.
- Tick data alone does not establish strategy profitability.
- Keep the $10 start, $50 WIN, $0 FAIL and otherwise UNRESOLVED daily challenge unchanged.
- Research only. No live order execution.

## Next calibration milestone

Run the read-only diagnostic from the exact BtcDana MT5 terminal and return its Experts-tab output. Then obtain a short BtcDana MT5 Bid/Ask tick export for spread and quote-quality calibration. Do not place a live order to test this. Until resolved, mark P/L conversions and performance estimates PROVISIONAL / NOT BROKER-VALIDATED.


## Updated diagnostic interpretation

The updated script uses the broker-reported minimum volume rather than assuming that 0.01 is always the minimum. It calculates hypothetical stop P/L through MT5 for BUY and SELL, then adds the configured fee assumptions and conservative adverse price allowances. With a $10 balance, the 1% budget is $0.10. If the $15/lot opening fee is confirmed and minimum volume is 0.01, the opening fee alone is $0.15, already above the $0.10 budget before market loss, slippage or any exit charge. That means the current $10 / 1% configuration cannot pass the risk gate at 0.01 lot under that fee schedule, even with a zero-distance stop. Do not remove the fee or loosen the risk cap to force a trade; first verify whether the fee is correctly interpreted and whether any permitted smaller contract/volume exists.

The MQL5 script was updated in GitHub, but it has not been compiled or run in MetaEditor. Treat it as pending terminal validation until the user supplies the Experts output.
