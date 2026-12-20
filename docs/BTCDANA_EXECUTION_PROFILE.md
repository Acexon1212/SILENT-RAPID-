# BtcDana XAU/USD execution profile — research only

## Status

BtcDana is the intended broker named for SILENT RAPID's execution-cost research. This document records public specifications only. It is **not** a broker-feed calibration and must not be used to claim that Dukascopy replay fills reproduce BtcDana execution.

Official pages checked: 2026-12-20.

- Standard XAUUSD: https://www.btcdana.com/products/quotes/XAUUSD
- XAUUSD Mini: https://www.btcdana.com/products/quotes/XAUUSD.m
- Account types and fees: https://www.btcdana.com/account-introduction/free
- Metals spread/fee FAQ: https://www.btcdana.com/products/variety/3-19

## Published symbol specifications

| Field | XAUUSD | XAUUSD Mini |
|---|---:|---:|
| Contract size | 100 oz | 20 oz |
| Minimum fluctuation | 0.01 | 0.01 |
| P/L for one 0.01 move per 1.00 lot | $1.00 | $0.20 |
| Published commission fee | $15/lot | $15/lot |
| Published swap fee | $2/lot | $2/lot |

The broker's pages identify the contract size and per-tick P/L. Confirm these values in the exact MT5 server/symbol specification before treating them as account execution parameters.

## Account-type distinction

BtcDana's account introduction describes:
- Standard MT5: floating spreads from 0 pips and an administration/commission fee shown as $15.
- Premium MT5: commission-free, with spreads starting from 10 pips and a stated minimum deposit of $200.

The metals FAQ separately says a $15/lot commission applies to MT5 Standard and BtcDana accounts, and describes a commission-free MT5 account. The public wording does not fully resolve the billing basis (per side vs round turn) or all symbol/account combinations. SILENT RAPID must therefore keep commission basis configurable and mark it **UNVERIFIED** until confirmed from the user's account specification or deal history.

## Live quote caution

The public metals page displayed a sample XAUUSD bid/ask spread of $0.22 when checked. This is a floating quote snapshot, not a historical spread guarantee, not an average, and not a substitute for BtcDana MT5 ticks.

## What remains unverified

Do not silently assume any of the following:
1. The user's account type (Standard, Premium, or BtcDana app account).
2. Exact MT5 server and symbol name (including whether the traded instrument is XAUUSD or XAUUSD.m).
3. Minimum volume, volume step, maximum volume, and stop/freeze levels.
4. Commission billing basis and whether the $15/lot is charged per side or round turn.
5. Actual spread distribution by session and during news.
6. Execution latency, requotes/rejections, slippage distribution, and stop execution behavior.
7. Account-currency conversion and margin/leverage rules.

## Backtest policy

- Keep the existing Dukascopy dataset labelled cross-venue research data. Do not apply BtcDana contract settings to it and call the result BtcDana-executable.
- Prefer BtcDana's own MT5 Bid/Ask tick export for broker-specific replay.
- Until BtcDana tick data is available, any BtcDana scenario must be labelled **ASSUMPTION-BASED / NOT BROKER-VALIDATED**.
- Do not count a strategy as profitable unless it remains profitable after spread, commission, adverse slippage, latency, and conservative fill assumptions.
- The $10-to-$50 daily challenge remains WIN at balance >= $50, FAIL at balance <= $0, and UNRESOLVED otherwise. No outcomes should be manufactured from missing data.

## Next calibration input

The single most important account detail to confirm is which BtcDana account the user intends to use: Standard MT5, Premium MT5, or the BtcDana app account. After that, collect the exact symbol specification from the user's MT5 app (symbol details / contract specification) and a short broker tick export if available.
