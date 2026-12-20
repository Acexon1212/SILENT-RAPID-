# SILENT RAPID sniper replay diagnostic — 15–19 December 2026

## Result

The GitHub Actions replay completed successfully, but it did **not** produce a trade. It found 8 M5/M15 signals and rejected all 8 at the configured 1% estimated-stop-risk gate.

- Starting balance: $10.00
- Approved risk budget per trade: $0.10
- Trades: 0
- Risk-limit rejections: 8
- Realized P/L: $0.00
- Profit factor / win rate: not applicable (no completed trades)
- Challenge wins: 0
- Daily drawdown lock: not triggered

This is a risk-gate rejection result, not evidence that the strategy is profitable or unprofitable.

## Signal-level risk diagnostic

The following values were independently reconstructed from the archived M5/M15 candle files using the strategy's current EMA20/EMA50, 20-bar breakout, 0.60 ATR body and 1.0 ATR stop rules. Estimated risk uses the replay's provisional $100 per $1 gold move per 1.00 lot, 0.01 lot, $15/lot opening fee and $0.02 adverse slippage per side.

| WAT signal time | Side | ATR / stop distance | Estimated stop risk | $0.10 budget |
|---|---:|---:|---:|---:|
| 16 Dec 14:10 | SELL | 4.3100 | $4.48 | Reject |
| 16 Dec 14:15 | SELL | 4.9078 | $5.08 | Reject |
| 16 Dec 14:35 | SELL | 6.5788 | $6.75 | Reject |
| 17 Dec 14:05 | BUY | 4.9631 | $5.13 | Reject |
| 18 Dec 14:35 | SELL | 4.5932 | $4.76 | Reject |
| 18 Dec 15:40 | SELL | 6.6036 | $6.77 | Reject |
| 18 Dec 15:45 | SELL | 5.9581 | $6.13 | Reject |
| 18 Dec 16:05 | SELL | 5.8161 | $5.99 | Reject |

Estimated risk ranged from about **44.8% to 67.7% of the entire $10 starting balance**, or roughly **44.8–67.7 times** the permitted $0.10 per-trade budget. The gate is therefore correctly preventing entries under the current provisional contract assumptions. Reducing or bypassing the risk limit to force trades would invalidate the agreed risk policy.

## Data coverage and missing 19 December row

The requested replay range was 15–19 December inclusive, but the downloaded Dukascopy tick file contains quotes only from:

- First tick: 15 Dec 2026 00:00:00.107 UTC
- Last tick: 18 Dec 2026 21:59:58.523 UTC (18 Dec 22:59:58.523 WAT)

The candle files end at 18 Dec 23:00 WAT. The daily output therefore contains 15, 16, 17 and 18 December only. There is no 19 December daily row because the replay records days only when a tick is observed; the requested final date had no tick data in the archive. It must not be silently counted as a completed no-trade day. The date was a Saturday, so a closed gold market is a plausible explanation, but the artifact alone does not prove why the provider returned no quotes.

Daily output as supplied:
- 15 Dec: UNRESOLVED, $10.00, 0 trades
- 16 Dec: UNRESOLVED, $10.00, 0 trades
- 17 Dec: UNRESOLVED, $10.00, 0 trades
- 18 Dec: UNRESOLVED, $10.00, 0 trades
- 19 Dec: no daily record / no quote coverage

## Important limitations

1. Dukascopy quotes are not BtcDana executable quotes. The $100-per-$1-per-lot multiplier and fee assumptions remain provisional.
2. The estimated-risk calculation is not a substitute for BtcDana/MT5 native `OrderCalcProfit` verification using the actual symbol specification.
3. The observed spread distribution in this archive was wide: median about $0.457, 90th percentile about $0.635, and 99th percentile about $0.785. The current replay does not impose a spread ceiling, so entry-cost realism needs further work before interpreting strategy performance.
4. Swap/rollover and broker-specific execution behaviour are not modelled.
5. This sample is diagnostic only. Do not tune the strategy on it and then call the same dates out-of-sample.

## Next research steps

1. Verify the contract multiplier, tick value, minimum volume, commission and margin with BtcDana's native MT5 symbol properties and `OrderCalcProfit`. Keep the 1% risk cap.
2. Add a spread-aware entry filter and measure how many signals remain; choose any threshold on a development sample, then evaluate it on a separate untouched period.
3. Improve replay reporting so requested dates with no quotes are explicitly labelled `NO_DATA` rather than omitted or called unresolved.
4. Run a broader, independent date sample after contract calibration. Report every day, including losses, no-trade days and data gaps.

**Conclusion:** the current 0-trade result is primarily a sizing/contract-calibration blocker under the $10 account and 1% risk rule. It is not a reason to loosen the risk gate, and it is not proof of a profitable strategy.
