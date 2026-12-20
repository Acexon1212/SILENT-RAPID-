# SILENT RAPID — Mode D XAUUSD $10 Survival Challenge

**Status:** Specification accepted for research implementation; not a profitability claim.  
**Mode:** Research/backtesting only. No live orders, deposits, withdrawals, or balance resets.

## 1. Account and challenge rules

| Parameter | Mode D |
|---|---:|
| Instrument | XAUUSD |
| Initial account equity | $10.00 |
| Leverage | 1:500 (user-confirmed setting; broker margin rules must still be calibrated) |
| Minimum volume | 0.01 lot |
| Maximum concurrent positions | 1 |
| Entry timeframe | M1 |
| Trend/context timeframe | M5 |
| Historical period | 12 months |
| Daily net-profit objective | +$50.00 |
| Deposits / withdrawals / resets | None |
| Compounding | Continuous; realized balance carries forward across all days |
| Stop loss | Mandatory on every position |
| Martingale | Disabled |
| Daily target hit | Close open position immediately using executable quote, then block entries for the rest of that WAT day |
| Daily target missed | Record a missed day and continue with the actual carried-forward account balance |
| Account failure | Broker stop-out under calibrated margin rules, or equity <= $0 |

**Critical accounting rule:** This is one continuous account, not a fresh $10 challenge every morning. The daily target is measured from the day's opening equity: a day succeeds when realized net P/L for that WAT day reaches +$50. A missed day does not reset balance or erase prior gains/losses. Daily reporting must show opening balance/equity, realized net P/L, closing balance/equity, target status, and any stop-out.

A daily target is an objective, not an assumed result. The simulator must never add $50 to the account merely because a day is marked successful.

## 2. Five strategies to compare

All five use M1 entries with M5 trend/context and identical historical data, execution assumptions, account rules, and cost model.

| ID | Strategy | Required signal definition |
|---|---|---|
| A | EMA momentum scalping | M5 EMA trend filter; M1 EMA alignment and closed-candle momentum confirmation. |
| B | Liquidity-sweep reversal | M1 takes a prior confirmed swing high/low, closes back inside, and confirms reversal; M5 context filter. |
| C | London session breakout | M5/M1 opening-range levels; enter only after a closed M1 breakout and retest/confirmation within a defined London window. |
| D | Previous high/low breakout | Closed M1 candle breaks a prior completed session/day high or low; no look-ahead to unfinished levels. |
| E | Trend pullback continuation | M5 trend alignment; M1 pullback into a defined EMA/value zone and closed-candle reclaim in trend direction. |

Before a strategy is scored, its exact indicator periods, swing confirmation rules, session timezone, entry timing, stop placement, target logic, and maximum holding time must be versioned in code. Swing highs/lows must be confirmed causally; no future candles may be used to label a past signal.

## 3. Candidate dynamic lot ladder

This is the user's aggressive candidate schedule. The backtest must apply it exactly as specified in the primary Mode D run and separately report its actual cash risk, margin use, and stop-out exposure. It must not be described as safe.

| Equity band | Lots | SL distance | TP distance | Gross stop risk* | Gross target* |
|---|---:|---:|---:|---:|---:|
| $10–$19.99 | 0.01 | $1.50 | $3.00 | $1.50 | $3.00 |
| $20–$39.99 | 0.02 | $1.50 | $3.00 | $3.00 | $6.00 |
| $40–$59.99 | 0.03 | $1.50 | $3.00 | $4.50 | $9.00 |
| $60–$99.99 | 0.05 | $1.50 | $3.00 | $7.50 | $15.00 |
| $100–$199.99 | 0.08 | $1.50 | $3.00 | $12.00 | $24.00 |
| $200–$499.99 | 0.10 | $1.50 | $3.00 | $15.00 | $30.00 |
| $500–$999.99 | 0.15 | $1.50 | $3.00 | $22.50 | $45.00 |
| $1,000+ | 0.20 | $1.50 | $3.00 | $30.00 | $60.00 |

*Assumes 100 oz per 1.00 lot, hence $100 per $1.00 XAUUSD move per lot. These gross values exclude spread, commission, slippage, swaps, gaps, and any broker-specific contract conversion. If the broker's actual contract or tick-value rules differ, the broker-calibrated result takes precedence and the discrepancy must be reported.

The simulator must not open a trade if its margin requirement exceeds available margin, volume is invalid for the symbol, or broker stop-out would already be triggered. No trade may be resized silently; any volume normalization must be explicit in the report.

## 4. Execution and account realism

- Prefer historical Bid/Ask ticks and variable spread. If only M1 bars are available, label the run lower-fidelity and do not claim tick-accurate fills.
- Use executable-side pricing: BUY enters Ask and exits Bid; SELL enters Bid and exits Ask.
- Include commissions, spread, slippage, swaps/financing, and gap-through-stop behavior wherever reliable inputs exist.
- A stop loss is mandatory at entry. If the market gaps through the stop, fill at the first available executable quote, not at the requested stop price.
- Enforce one open position maximum, no martingale, no averaging down, and no additional deposits.
- Use WAT (UTC+1) for daily accounting; document each strategy's session windows in WAT.
- Model leverage as a margin constraint, not as a profit multiplier.
- Broker stop-out level, contract size, tick size/value, volume step, margin calculation, commission schedule, swap, and trading sessions must be calibrated before calling the run broker-specific.
- Existing historical BTCDana information previously supplied included a 100 oz contract and a $15/lot fee; the exact fee basis and current 1:500 margin/stop-out rules remain unverified. Do not treat the fee as confirmed round-trip cost until checked against current contract terms.

## 5. Twelve-month data plan

1. Use one common 12-month XAUUSD history for all five strategies.
2. Prefer tick data for execution simulation; retain M1 and M5 bars for signal generation.
3. If a full-year tick archive is too large or unavailable on the free phone-only workflow, use full-year M1 bars for broad screening, then tick-test shortlisted candidates on representative periods. Clearly distinguish these two evidence levels.
4. Validate timestamp timezone, missing sessions, duplicates, spread fields, candle completeness, and data gaps.
5. Use chronological development/validation/test partitions. Freeze strategy parameters before the final untouched holdout. Do not repeatedly tune on the holdout.
6. All five strategies must use identical dates and cost assumptions.

## 6. Required report

For each strategy, report:
- Starting and final balance/equity; net profit; total trades; wins/losses; win rate; gross profit/loss; profit factor; expectancy; average win/loss; largest win/loss.
- Maximum balance drawdown and maximum equity drawdown; longest losing streak; margin level minimum; margin-call/stop-out events.
- Successful $50 days, missed $50 days, consecutive successful days, and longest sequence of missed days.
- Days with no valid signals, trades rejected for margin, and trades rejected for invalid volume or unavailable data.
- Fees, spread, slippage, swaps, and gap losses separately.
- Whether the account survived the entire period without any deposit, withdrawal, or reset.
- Out-of-sample results separately from development results.

The overall winner is not simply the strategy with the highest final balance. Rank primarily by out-of-sample account survival and drawdown, then successful-target-day frequency, net return, and stability. Report all five strategies, including failures.

## 7. Known feasibility risks

- At 0.01 lot with a 100 oz contract, a $1.50 stop is about $1.50 gross risk before costs: 15% of a $10 account.
- At $10, approximate margin for 0.01 lot is XAUUSD price × 1 oz ÷ 500. At a $3,000 gold price this is about $6, leaving roughly $4 before spread, floating loss, and broker-specific margin buffers.
- The requested $50 daily net target is 500% of initial equity on day one. It is not a reasonable expectation and may be incompatible with survival.
- A broker-specific conclusion is not possible until current BTCDana XAUUSD specifications and stop-out rules are verified.

## 8. Implementation status

The current SILENT RAPID engine is a research-only M5/M15 signal/replay system. It currently models a daily $10 challenge reset and absolute $50 equity lock, and it does not yet implement this Mode D continuous-account model, M1/M5 five-strategy suite, dynamic lot ladder, or full broker margin/stop-out simulation.

Do not label existing M5/M15 replay results as Mode D results. Implement Mode D as a separate versioned engine/configuration so previous research remains reproducible.
