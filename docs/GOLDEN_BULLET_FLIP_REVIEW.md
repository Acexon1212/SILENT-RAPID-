# GoldenBulletFlip review and safe research port

## Decision

The supplied `GoldenBulletFlip.mq5` is an executable, high-risk EA. Do not attach it to a real account in its current form. A separate research-only port is committed as:

- `mql5/GoldenBulletFlip_ResearchLogger.mq5`
- `mql5/BtcDanaContractDiagnostic.mq5`

The research logger has no `CTrade`, `Buy`, `Sell`, `PositionClose`, or `PositionModify` calls. It observes completed M5 candles, builds the 11:00–12:00 WAT range, checks a close outside the range during 13:00–17:00 WAT, applies the spread filter, and writes one candidate signal per WAT day to a CSV file. It does not open, close, or modify positions.

## Problems in the supplied EA

1. **Position size is incompatible with the challenge risk limit.** With the user's previously reported contract assumption of $100 P/L per $1 XAUUSD move per 1.00 lot, a $2 stop at 0.02 lot is about $4 before costs. At 0.01 lot it is about $2. Add the reported $15/lot opening fee ($0.30 at 0.02 lots), then spread, slippage, possible exit commission and swap. This is not close to a 1% risk budget on $10 ($0.10).
2. **The spread comment is digit-dependent.** 250 points equals $0.25 only if `SYMBOL_POINT=0.001`; if point is 0.01 it equals $2.50. Use the actual symbol point and tick size, not a hardcoded point conversion.
3. **The range reads shift 0**, a candle still being formed. A range must be built from completed candles only.
4. **The breakout condition is checked on every tick** without a new-M5-bar guard. It can re-evaluate the same closed candle repeatedly.
5. **The reset uses only `dt.day`**, so a date key including year/month/day is safer.
6. **The hours are server time**, not the agreed WAT schedule. The logger uses an explicit server-to-WAT offset input. Default -1 assumes the previously reported GMT+2 server; adjust it if the broker changes its server offset for DST.
7. **`PositionsTotal()==0` and the close-all loop are account-wide.** They can be affected by or close unrelated positions. A production EA must filter symbol and magic number, unless account-wide management is explicitly intended.
8. **CTrade bool return values are not execution confirmation.** MetaQuotes says to inspect `ResultRetcode()` after PositionClose/PositionModify. The supplied EA does not verify these results.
9. **Fixed $0.30 break-even buffer is not a commission calculation.** It ignores actual deal commission, volume, currency conversion and exit costs.
10. **Leverage does not make the risk acceptable.** Margin availability and stop-loss risk are different quantities.

## Read-only MT5 contract diagnostic

Compile and run `mql5/BtcDanaContractDiagnostic.mq5` on the broker's MT5 desktop terminal, attached to the exact gold symbol. It prints:

- tick size, tick values, point, digits, contract size, volume constraints and spread;
- estimated BUY and SELL P/L for a $2 price move at 0.01 lots using `OrderCalcProfit`;
- an indicative margin requirement using `OrderCalcMargin`;
- the reported opening-fee assumption and comparison with a $0.10 risk budget.

It sends no orders. `OrderCalcProfit` estimates P/L in the account currency but does not include commission, slippage or future spread changes. Save the Experts/Journal output and share it for calibration.

## Important limitations

- MQL5 files have been added to GitHub but have **not** been compiled by MetaEditor in this workflow. Python CI does not compile MQL5.
- Running an EA or script requires MT5 desktop or a compatible VPS. The MT5 mobile app cannot compile or run these files.
- The logger's default server-to-WAT offset is -1 (GMT+2 server to WAT). Verify the broker's current server time before relying on its timestamps.
- The logger is a signal recorder, not the full M5/M15 EMA sniper strategy and not a profitability claim.
- No live execution is authorized or implemented in the research files.
