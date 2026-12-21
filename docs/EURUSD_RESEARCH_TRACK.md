# EURUSD Research Track — Migration Plan

**Track:** EURUSD  
**Base repository:** SILENT RAPID  
**Branch:** eurusd-research-transition  
**Status:** setup / broker specification required  
**Execution:** research and paper simulation only; no order-send functionality.

## 1. Separation from the XAUUSD programme

The XAUUSD notebooks, quote archives, manifests, experiment records, assumptions and results remain historical gold research. They must not be renamed, overwritten, or mixed with EURUSD data.

The generic tick replay engine is instrument-agnostic in its price arithmetic, but every monetary conversion and execution assumption must be supplied from the EURUSD broker specification.

## 2. Current research objective

The user's current requested challenge is a $10 starting balance seeking $50 net profit on each required trading day. The working survival floor is $8, with a maximum planned loss budget of $0.10 per trade (1% of the initial $10). These are experimental constraints, not a forecast or achievable-return claim.

Important repository-history distinction: older XAUUSD V13/V16 records and README sections refer to a $30 daily target and different historical challenge rules. Do not rewrite those historical records. The EURUSD track must record its $50 objective explicitly as a new experiment version. Resolve any difference between the $8 survival floor and legacy failure-balance behavior in a dedicated EURUSD account-state test before replay.

No martingale, balance reset, deposit, forced entry, or live order execution. One position at a time. If the broker minimum volume cannot meet the risk budget after costs, reject the trade.

## 3. EURUSD broker profile — required before monetary backtests

Collect from the exact intended broker account and exact Market Watch symbol:

- Symbol name and suffix (for example EURUSD, EURUSD.a, or EURUSDm).
- Account currency.
- Digits, point, tick size, tick value (profit and loss).
- Contract size and calculation mode.
- Minimum volume, maximum volume, volume step.
- Current and historical Bid/Ask spread.
- Commission schedule, including whether charged per side or round trip.
- Swap/financing and any intraday financing rules.
- Leverage, margin calculation, stop-out and margin-call levels.
- Stop/freeze levels, execution and filling modes.
- Trading sessions and broker server timezone.

Use MT5 OrderCalcProfit and OrderCalcMargin diagnostics to verify account-currency loss and margin at minimum volume. Do not infer pip value from a generic online convention. A standard EURUSD pip is 0.0001 in price terms, but actual account-currency value depends on volume, contract specification and account conversion.

## 4. Data requirements

Preferred: historical Bid/Ask ticks exported from the intended broker's MT5 terminal. Preserve raw exports, timestamps, exact symbol, broker/server, account currency, export range and file hashes.

Dukascopy or another independent source may be used as a clearly labelled proxy for exploratory research only. Never label proxy fills as broker-executable and never combine proxy and broker feeds in one replay.

No synthetic tick generation, forward-fill of missing quotes, or OHLC reconstruction of tick ordering. Report gaps, weekends, stale quotes, invalid/crossed quotes and spread distributions.

## 5. Strategy research sequence

1. Verify EURUSD contract and minimum-volume affordability.
2. Acquire and audit historical Bid/Ask tick data.
3. Establish baseline spread, volatility, tick activity and WAT-session distributions.
4. Re-run the existing causal strategy hypotheses as separate EURUSD experiments; do not port XAUUSD price thresholds.
5. Test ADX/+DI/-DI regime context and reject higher-timeframe disagreement as a separately registered experiment.
6. Compare liquidity-sweep/market-structure entries and ATR versus swing stops only after data and cost gates pass.
7. Freeze parameters on development data, then evaluate a later chronological holdout with unchanged costs.
8. Score net P/L, profit factor, trade count, drawdown, $8 survival, daily $50 target days, missed days, margin rejects and cost share. Include inactive/no-data days transparently.

## 6. EURUSD-specific adaptations

- Convert pip/point distances using the actual symbol digits and point size.
- Use executable-side fills: BUY at Ask and exit at Bid; SELL at Bid and exit at Ask.
- Model variable spread, commission, slippage and latency independently.
- Recalculate ATR, stop, target, break-even and trailing distances in EURUSD price units.
- Use broker-specific contract and account-currency P/L calculations.
- Treat London/New York session labels in WAT with daylight-saving-aware UTC conversion; do not hard-code a fixed UTC offset for those sessions year-round.
- Avoid assuming gold's volatility, spread limits, tick velocity, stop distances, lot affordability or strategy thresholds transfer to EURUSD.

## 7. Acceptance gates

A candidate cannot be called validated unless data provenance and chronology pass; broker symbol specifications are verified; the cost model is explicit and independently checked; risk and margin gates pass at minimum volume; no look-ahead or incomplete-candle leakage is found; development and later holdout are separated chronologically; all trades, rejected signals, missed sessions and daily account states are accounted for; and the candidate survives realistic spread/slippage sensitivity.

Passing tests verifies implementation behavior, not profitability. No candidate is approved for live execution by this track.