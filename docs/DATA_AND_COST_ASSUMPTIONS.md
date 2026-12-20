# Data and cost assumptions

## Market data quality

The preferred input is the broker's MT5 tick stream containing timestamp in milliseconds, Bid and Ask. Keep every tick in chronological order, including distinct ticks with identical millisecond timestamps. OHLC candles are useful for strategy research but cannot reconstruct the sequence of quote updates or the true spread path.

## Executable prices

- BUY entry: Ask.
- SELL entry: Bid.
- BUY exit: Bid.
- SELL exit: Ask.

The current cost estimator takes expected favourable movement in **mid-price units** and uses the current spread as a proxy for the exit spread. This is a deliberately simple first model. It must be replaced or calibrated with observed spread-at-exit distributions before any performance claim.

## Money conversion

The ContractSpec value is the account-currency P/L for a 1.0 price-unit move at 1.0 lot. It must come from the broker's symbol specification or a broker-verified calculation. XAUUSD contract size, tick size, tick value, account currency conversion and commission differ between brokers and account types.

The example contract in the unit tests is a synthetic arithmetic fixture, not a recommendation or claim about any broker.

## Slippage

Slippage is measured as adverse difference between requested executable price and fill price. The estimator uses the median of previously observed adverse slippage samples and charges an estimate on both entry and exit. A live execution adapter would be needed to gather real fills; this repository intentionally contains no order sender.

## Starter thresholds

The values in `GateConfig` are software defaults for tests and initial wiring only. They are not broker-calibrated settings and must not be treated as suitable live-trading thresholds. Calibrate them on training ticks by symbol, broker, account type and session, then freeze them before chronological holdout validation.

## Entry gate

The gate rejects stale quotes, excessive or expanded spread, insufficient/excessive velocity when configured, misaligned velocity when configured, non-positive expected net value and inadequate expected-gross-to-cost ratio.

Velocity is based on midpoint changes across elapsed time. It is not trade direction proof and can be zero when the available tick history does not span the configured lookback.

## Avoiding look-ahead

At each decision timestamp, only ticks at or before that timestamp may be used. Slippage estimates must use previously observed fills only. Spread baselines must be rolling and causal. Freeze all thresholds before the final chronological holdout.

## What is not yet modelled

- Broker-specific order rejection, requotes and partial fills.
- Latency between signal, request and fill.
- Exit-time spread distribution (the first version uses current spread).
- Market depth and queue position.
- Swap, financing and currency conversion where applicable.
- A strategy-specific forecast of expected favourable movement.

Until those items are calibrated, results are research diagnostics, not evidence of profitability.


## Tick-replay backtest conventions

The paper replay consumes an independently generated signal CSV and a broker tick CSV. It does not currently discover entries by itself. It enters on the first quote strictly after signal time plus configured latency, rejects signals that arrive too late, and permits only one open position at a time.

BUY opens at Ask and closes at Bid; SELL opens at Bid and closes at Ask. Adverse slippage is applied against the position on both fills. Stop/target checks use executable exit-side quotes. Round-trip commission is deducted at close. A position still open at the end of a file is marked out at the final available quote and labelled END_OF_DATA; this is not a normal strategy exit and should be excluded from closed-trade performance claims or treated separately.

Challenge day boundaries default to Nigeria local time (UTC+1). The simulator closes any open trade at the last quote of the prior WAT day, records that day's result, then starts a fresh $10 challenge. Once a day reaches $50 or $0, no more entries are accepted for that day.

This first replay version is intentionally single-position and fixed-slippage. It does not yet simulate broker margin, stop gaps beyond observed ticks, requotes, partial fills, variable latency distributions, or dynamic lot sizing. Those need broker-specific calibration and separate tests.
