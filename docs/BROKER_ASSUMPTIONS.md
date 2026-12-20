# Broker Assumptions — BTCDana Reference

All values below are research assumptions until verified against the account's current contract specification, fee schedule, and execution records.

| Parameter | Primary model | Secondary diagnostic |
|---|---:|---:|
| Instrument | XAUUSD | — |
| Fixed volume | 0.01 lot | — |
| Contract size | 100 oz/standard lot | — |
| Exposure | 1 oz-equivalent unit | — |
| Leverage | 1:500 | — |
| Margin | Entry price × exposure / 500 | Fixed $4.57 |
| Entry commission | $0.15 | — |
| Exit commission | $0.15 | — |
| Entry slippage allowance | $0.05 | — |
| Exit slippage allowance | $0.05 | — |
| Maximum entry spread | $0.80 | — |
| Stop-out | 50% margin level | — |
| Session | 01:00–20:00 UTC | — |

## Quote-side rules

- BUY enters ASK and exits BID.
- SELL enters BID and exits ASK.
- Historical BID and ASK OHLC must be used.
- Spread is already represented by the opposite-side executable quote at exit; do not subtract it twice.
- Entry spread is checked once for admission. Entry price slippage is applied once.
- Fees and exit slippage are charged once per completed trade.

## Execution requirements

Model opening gaps through stops at the executable opening quote; margin/stop-out before/at the relevant price; insufficient-margin rejection; adverse slippage; no overnight holding; and intrabar uncertainty. When M1 OHLC cannot establish event order and both stop and target are touched, use stop-first. M1 is not tick-perfect.

## Current caveats

The fee, margin, stop-out, and slippage assumptions are not independently verified BTCDana facts. The broker profile audit records unresolved specification discrepancies. Results must be described as historical quote-proxy simulations under explicit modeled assumptions, not broker-executable performance.

The legacy notebook's `COST81` is entry fee + exit fee + exit slippage × exposure. Keep entry slippage in entry price/required funds, not in exit cost. Preserve parameter separation so future broker evidence can change assumptions without rewriting strategy definitions.
