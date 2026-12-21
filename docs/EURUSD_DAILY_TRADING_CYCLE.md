# SILENT RAPID — EUR/USD Daily Trading Cycle

**Status:** Official operating specification  
**Branch:** `eurusd-v1-research`  
**Daily net objective:** USD 30  
**Account:** One continuous USD 10 starting account; no resets or deposits

## Daily cycle

1. **Start of trading day**
   - Load the continuous account state, prior-day balance, challenge status, broker configuration version and data-quality status.
   - Set the daily net objective to USD 30. Do not reset the account or erase a prior challenge failure.

2. **Analyse market conditions**
   - Check data completeness, quote freshness, spread, volatility, liquidity proxies, session context, calendar events and abnormal conditions.
   - Use timezone-aware session definitions. Do not hard-code a single session as universally best.

3. **Identify market regime**
   - Produce causal regime labels and confidence/evidence using information available at the decision timestamp only.
   - If data is stale, incomplete or abnormal, block entries and record the reason.

4. **Evaluate available strategies**
   - Evaluate all enabled strategy modules suitable for the current regime.
   - Compare estimated expectancy after spread, commission, slippage and execution delay.
   - Include BUY, SELL and NO TRADE candidates. Apply frozen selection rules; do not select a strategy merely because the daily target remains unmet.

5. **Evaluate predictive evidence**
   - Check calibrated probability, expected net P/L, stop-loss risk, expected adverse excursion, expected duration and signal quality.
   - Reject unsupported or conflicting opportunities. No model may use future data.

6. **Verify account survival**
   - Recalculate current balance, floating equity, used/free margin, margin level, permitted lot sizes, stop-out distance, remaining daily loss allowance and all risk constraints.
   - Reject unaffordable or constraint-violating positions. Broker assumptions must be labelled unverified until evidenced.

7. **Valid opportunity decision**
   - **NO:** Continue monitoring and analysis only while the trading window and data-quality rules permit. A no-trade day is a missed $30 target.
   - **YES:** Submit a simulated order through the event-driven execution model, only if all pre-trade checks pass.

8. **Manage open position**
   - Enforce one open position maximum.
   - Model bid/ask side, spread, commission, slippage, partial/rejected fills where supported, stop-loss execution and margin changes.
   - Update floating equity and margin throughout the trade.
   - Close or manage using the selected exit rules. Do not escalate size to recover losses.

9. **Calculate net P/L**
   - Reconcile realized profit/loss after all trading costs.
   - Calculate the remaining amount to the $30 daily objective using realized net P/L, not gross or floating profit.
   - If realized daily net P/L is at least $30, stop opening new trades for that trading day and save the daily result.
   - If below $30, reassess market evidence and risk. Continue only if a new independent opportunity passes every gate. Never force a trade.

10. **Session end**
    - Close any remaining open position before the defined trading-day cutoff; no overnight positions in the initial research.
    - Reconcile final realized net P/L and closing account balance.
    - Score the day:
      - TARGET ACHIEVED: net realized P/L >= USD 30.
      - POSITIVE BELOW TARGET: 0 < net realized P/L < USD 30.
      - BREAK EVEN: net realized P/L = 0.
      - LOSING DAY: net realized P/L < 0.
      - NO TRADE: no executed trades; net P/L = 0.
      - MARGIN BLOCKED / STOP-OUT: record separately, and score target as missed if the day is valid.
      - MISSING DATA: separately excluded from valid-day scoring under the frozen completeness policy; never mark as a win.
    - Any valid day below USD 30 permanently marks the official 100%-achievement challenge FAILED. Continue the same account chronologically for research; do not reset or hide the failure.
    - Persist all trades, quotes/data manifest, parameters, costs, balance/equity path, decisions, rejections, logs, daily score and code/experiment identifiers for the next day.

## Non-negotiable controls

- Mandatory objective does not authorize forced trades, fabricated fills or unlimited risk.
- No martingale or loss-recovery escalation.
- No daily account reset or capital injection.
- No overnight positions; close all positions at session end.
- One open position at a time; sequential trades are allowed.
- Stop initiating trades immediately once daily net realized profit reaches USD 30.
- Keep perfect-hindsight diagnostics completely separate from causal trading logic.
- Report the primary achievement rate against all required valid sessions, not just traded or strategy-eligible days.
- A historical pass is not a promise of future performance.
