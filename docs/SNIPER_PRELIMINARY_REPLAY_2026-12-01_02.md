# SILENT RAPID — preliminary sniper replay

**Status: diagnostic only; not a profitability validation.**

## Data and assumptions

- Source: Dukascopy XAUUSD Bid/Ask tick archive, 1,039,231 ticks, 1–2 December 2026 UTC.
- Feed match: **not BtcDana**. These are proxy market ticks.
- Candles: M5 and M15 OHLC aggregated from Bid ticks to match the user's MT5 chart mode (By bid price). Candle timestamps represent candle close.
- Strategy: M15 EMA20/EMA50 direction; completed M5 close beyond the prior 20-bar high/low; impulse body at least 0.60 ATR; stop 1 ATR; target 1.8R.
- Replay assumptions: 0.01 lots, $100 per $1 price move per 1.00 lot (user-reported but still unconfirmed in MT5), $15/lot opening fee, $0.02 adverse slippage per side, 250 ms entry latency, 45-minute max hold, three-entry daily cap.
- No swap/rollover model. Dukascopy spreads/fills do not prove BtcDana execution costs.

## Diagnostic replay without the 1% risk gate

The strategy produced six candidate signals during the available WAT session, all BUY. The three-entry daily cap allowed the first three entries.

| WAT entry | Side | Net P/L | Exit | MFE | MAE | Balance after |
|---|---:|---:|---|---:|---:|---:|
| Dec 2, 13:25 | BUY | -$3.01 | Stop | +$0.07 | -$2.84 | $6.99 |
| Dec 2, 13:50 | BUY | -$3.02 | Stop | +$0.97 | -$2.85 | $3.97 |
| Dec 2, 14:20 | BUY | -$0.16 | Stop after break-even activation | +$2.47 | -$0.47 | $3.81 |

- Trades: 3; wins: 0; losses: 3.
- Net P/L: **-$6.19**.
- Win rate: 0%; profit factor: 0.
- Daily outcomes: Dec 1 WAT — no trades, $10.00, UNRESOLVED (dataset begins one hour into the WAT day); Dec 2 WAT — three trades, $3.81, UNRESOLVED; Dec 3 WAT — no trades, $10.00, UNRESOLVED (partial final WAT day only).
- Challenge outcome for Dec 2: **UNRESOLVED**, not a win or a failure.
- The $50 equity lock was never reached.
- The third trade reached the break-even trigger, but the stop fill still realized a small loss after quote movement, spread and slippage. A stop does not guarantee an exact break-even fill.

This is a severe negative diagnostic. It is not a reason to widen stops or retune against the same two days.

## Effect of the 1% risk gate

The integrated sniper runner now enforces a maximum estimated risk of 1% of the $10 daily starting balance: **$0.10 per trade**. At the broker's stated minimum 0.01 lot, the six signals imply estimated stop risks of approximately $2.88, $3.01, $4.30, $5.29, $6.00 and $7.03, including the configured adverse exit slippage and opening fee.

Therefore **all six signals are correctly rejected** by the 1% risk gate at 0.01 lots. The daily 2% drawdown lock is also active. The $10 challenge and a 0.01 minimum lot are not compatible with this ATR stop strategy under a 1% risk limit.

## Decision

Do not deploy this strategy live and do not claim it is profitable. Keep the 1% risk gate enabled; do not bypass it merely to create trades. Resolve the MT5 tick-value/contract-specification discrepancy with the read-only `OrderCalcProfit` diagnostic, then acquire broker-matched historical ticks. Any further strategy changes must be evaluated on later unseen dates, with daily P/L—including no-trade days—reported individually.
