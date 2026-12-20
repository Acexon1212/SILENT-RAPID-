# SILENT RAPID: profit lock, session, protection and sniper-entry policy

## Status
Implemented as **research/backtest policy code only**. No MT5 order-send, close-position,
or auto-trading switch is wired. The policy emits a close-all-and-lock decision for a
simulator or a separately reviewed broker adapter to consume. A live broker can reject,
delay or partially fill close requests, so detection at a tick timestamp is not a guarantee
of closure at that exact millisecond or at exactly $50 realized balance.

## Rules
1. **Daily equity lock:** target $50.00 equity. On the first observed tick where equity
is at least $50.00, latch the WAT day, emit CLOSE_ALL_AND_LOCK, and block entries
for the rest of that WAT date. A new WAT date resets the latch. Equity must be
mark-to-market and include floating P/L and all accrued costs in an integrated replay.
2. **Session:** fixed 13:00 inclusive to 17:00 exclusive WAT. This is a user-selected
clock window, not a claim that liquidity or directional moves are guaranteed.
The London/New York overlap shifts relative to WAT when either market changes DST;
the fixed window does not automatically follow that shift.
3. **Break-even/trailing:** trigger at $1.25 net floating profit by default. The stop is
moved to entry plus/minus the known opening commission reserve. Optional trailing
distance can tighten further. Stops never loosen. Swap, slippage, spread and any
additional broker charges must be included in the fee reserve to call this true net
break-even.
4. **Sniper entries:** M15 EMA20/EMA50 trend alignment plus a completed M5 candle
closing beyond the previous 20-bar high/low, with body at least 0.60 ATR. Initial
stop is 1 ATR and target 1.8R. The daily limiter allows at most three entries;
it never forces one. No signal is emitted if the conditions are absent.

## Important calibration limits
BtcDana MT5 previously reported tick size/value as zero while public contract details
suggested different values. Do not assume the current price-value multiplier or commission
reserve is exact until verified from MT5 OrderCalcProfit and live demo quote observations.
The $1.25 trigger is an account-currency floating P/L threshold, not a $1.25 gold-price move.

## Validation
Unit tests cover lock timing/latching/reset, WAT session boundaries, fee-reserved break-even,
never-loosen trailing behavior, daily entry cap, and a causal closed-candle breakout example.
These tests validate code behavior, not profitability. A fresh chronological out-of-sample
tick replay with BtcDana-calibrated costs is still required.


## Tick-replay integration
The event-driven replay now evaluates mark-to-market equity on every received tick while a position is open. At or above the daily target it closes the simulated position using the executable-side quote plus adverse slippage, books all configured fees, latches the day, and rejects subsequent entries. The result status is `WON_EQUITY_LOCK`; ending realized balance is reported separately because a real close can slip below the trigger equity.

The replay also supports a configured WAT session, a daily maximum entry count, and the break-even/trailing stop. The `run_tick_backtest.py` CLI now defaults to 13:00–17:00 WAT, at most three entries, and a $1.25 account-currency protection trigger. These controls are replay controls only. The strategy signal generator separately rejects M5 signals outside the WAT window.
