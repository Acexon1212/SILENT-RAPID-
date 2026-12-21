# SILENT RAPID

**Research-only XAUUSD rapid-scalping system. No live order execution.**

This repository starts the real SILENT RAPID codebase. The first milestone is execution-aware market research: the system must understand executable Bid/Ask prices, changing spread, tick velocity, quote freshness, slippage, entry timing, and whether expected movement can pay all estimated trading costs.

## Safety and current status

- Research and paper simulation only. No order-send function is included.
- The MT5 Expert Advisor in `mt5/SilentRapidTickCollector.mq5` only records quotes; it never trades.
- Do not use assumed contract specifications for live decisions. Confirm symbol contract size, tick value, volume step/minimum, commission, and execution rules with the broker.
- The official research benchmark is one continuous $10 account seeking $30 NET new profit on each required trading day, with fixed 0.01 lot, 1:500 leverage, no deposits/resets/martingale, one open position at a time, no overnight positions, and all costs included. A missed day fails the challenge while account measurement continues. This is an experimental objective, not a promise or forecast.
- Candle OHLCV data cannot reconstruct true historical Bid/Ask ticks or actual slippage. Use broker-exported ticks for meaningful execution validation.

## Repository layout

```
mt5/                  MT5 quote collector and read-only spec diagnostic
src/silent_rapid/     Tick, microstructure, execution and gate logic
tests/                Unit tests
examples/             CSV replay and data tools
```

## Quick start

Python 3.11+:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
python examples/replay_ticks.py examples/sample_ticks.csv
```

## Tick CSV format

Required columns: `time_msc,bid,ask`. Optional columns: `last,volume,flags`.

Use timestamps in Unix milliseconds. Prices must be positive and Ask must be greater than or equal to Bid. The collector writes a header and appends ticks to a CSV file in the MT5 common files folder.

## Legacy daily challenge prototype

`DailyChallenge` is an older isolated $10-to-$50 paper-day bookkeeping prototype. It is **not** the official SILENT RAPID objective and must not be used to reset or combine the continuous research account. The current $10-start / $30-net-per-day continuous-account research is implemented in the V13.4 and V16 replay modules below.

## What the engine measures

1. **Bid/Ask:** BUY is evaluated from Ask and SELL from Bid; mid-price is used only for movement measurements.
2. **Spread:** current spread, rolling median and 95th percentile; sudden spread expansion can block entry.
3. **Tick velocity:** mid-price change per second over configured time windows; velocity is descriptive, not a standalone trade signal.
4. **Quote freshness:** stale, invalid or crossed quotes are rejected.
5. **Slippage:** adverse fill-price difference is recorded in price units and estimated from observed fills.
6. **Cost coverage:** expected gross movement is compared with spread, estimated round-trip slippage and commission before a signal can pass.

## Important implementation boundary

The gate accepts a strategy's expected favourable movement as an input. It does not invent a price forecast. A strategy must produce that estimate using information available at the signal timestamp; otherwise the cost-coverage result is not meaningful.

## Tick-replay paper backtest

The replay engine in `src/silent_rapid/backtest.py` accepts chronological Bid/Ask ticks and either a CSV of precomputed strategy instructions or closed M5/M15 candles through the sniper pipeline. It models Ask-entry/Bid-exit for BUY, Bid-entry/Ask-exit for SELL, adverse slippage on both fills, round-trip commission and a separately modelled one-time opening fee, stop/target triggers, maximum holding time, and one open position at a time. It resets the challenge at Nigeria time (UTC+1) midnight by default. It does **not** invent strategy signals.

Signal CSV columns: `signal_time_msc,side,stop_distance,target_distance,lots`; optional columns: `max_hold_ms,strategy`. Entry uses the first quote strictly after the signal plus configured latency.

Example command (replace every cost input with verified broker values):

```bash
python examples/run_tick_backtest.py ticks.csv signals.csv \\
  --value-per-price-unit-per-lot 20 \\
  --commission-per-lot 0 \\
  --opening-fee-per-lot 15 \\
  --slippage-per-side 0.02
```

For BtcDana Standard XAUUSD, the Rules page implies $100 per $1.00 price move per lot and the public fee help describes $15 per lot charged once on opening. However, the user's MT5 Specification screen displayed Tick size 0.00 and Tick value 0. The multiplier is therefore **provisional**; do not treat a replay as broker-validated until the discrepancy is resolved. Use `--opening-fee-per-lot 15` only when the account's fee schedule is confirmed, and do not also set a $15 round-trip commission. Slippage remains uncalibrated. Dukascopy ticks are not BtcDana broker data.

The runner exports actual completed fills and daily challenge outcomes. A day is recorded as `WON` at $50 or above, `FAILED` at $0, and `UNRESOLVED` if the available day ends between those boundaries. It does not silently count an unfinished day as a win or failure.

## BtcDana MT5 specification diagnostic

The read-only script `mt5/InspectXauUsdSpecification.mq5` prints the live symbol properties and uses `OrderCalcProfit` for hypothetical $0.01 price moves at 0.01 and 1.00 lots. It has no order-send, modify or close calls. Run it on the exact XAUUSD chart in the BtcDana desktop MT5 terminal, then return the **Experts** tab output. Full instructions and the unresolved fields are in [docs/BTCDANA_EXECUTION_PROFILE.md](docs/BTCDANA_EXECUTION_PROFILE.md). Do not place a trade to test tick value.

## Historical tick acquisition

For broker-specific historical Bid/Ask data, see [docs/HISTORICAL_TICK_DATA.md](docs/HISTORICAL_TICK_DATA.md). If you are using a phone and cannot run desktop MT5, the repository also has a [manual GitHub Actions workflow](.github/workflows/download-xauusd-ticks.yml) that downloads up to 7 calendar days of Dukascopy XAUUSD tick data and uploads a short-lived artifact. Open the repository's **Actions** tab, select **Download XAUUSD research ticks**, choose the UTC start/end dates and run it. The artifact includes raw and normalized ticks plus source metadata. This is independent research data, not your broker's execution feed.

On a Windows desktop with MT5 installed, the read-only exporter can request the broker's historical ticks:

```bash
python examples/export_mt5_ticks.py --symbol XAUUSD --from-date 2026-01-05 --to-date 2026-01-09 --output broker_ticks.csv
```

Use the exact symbol name from the broker's Market Watch. The exporter requests UTC days, preserves same-millisecond quotes and stops on invalid or out-of-order quotes. It does not send orders. The MetaTrader5 Python package and a running/available MT5 terminal are required.

## Post-trade scalping diagnostics

After a completed replay, measure what each trade actually experienced. The diagnostic tool computes executable-side maximum favourable/adverse excursion (MFE/MAE), entry/exit spread, holding time, exit reason, net expectancy, profit factor and trade-sequence drawdown:

```bash
python examples/analyze_trade_diagnostics.py ticks.csv completed_trades.csv \
  --value-per-price-unit-per-lot 100 \
  --output trade_diagnostics.csv
```

MFE/MAE are **post-trade explanations only**. They must not be used as features for the same trade's entry decision. The contract multiplier is explicitly required and remains provisional until confirmed by the intended broker's terminal specification. Use the output to identify whether losses came from adverse movement, poor follow-through, exit timing or costs before changing a strategy.

## Causal entry-spread sensitivity experiment

Compare the unfiltered replay with fill-time spread limits without changing the offline strategy instructions:

```bash
python examples/analyze_spread_filter.py ticks.csv \\
  --strategy EMA=ema_signals.csv \\
  --strategy SupportResistance=sr_signals.csv \\
  --strategy VolatilityBreakout=breakout_signals.csv \\
  --thresholds 0.45,0.50,0.55,0.60 \\
  --value-per-price-unit-per-lot 100 \\
  --opening-fee-per-lot 15 \\
  --slippage-per-side 0.02 \\
  --latency-ms 250 \\
  --output spread_filter_experiment.csv
```

The filter is evaluated against the actual executable spread at the first eligible fill quote; rejected entries do not open positions, and the replay continues chronologically so later signals can still be considered. The baseline and every threshold use the same ticks, instructions, fees, slippage and latency. This is a sensitivity experiment on the selected sample, not an independent validation set. Do not choose a threshold and report it as profitable without freezing it and testing on later unseen dates and broker-matched quotes.

## Regime-conditioned strategy research

After replay, attribute completed trades to the market conditions at their entry time and compare strategy results:

```bash
python examples/analyze_regimes.py ticks.csv completed_trades.csv \\
  --output regime_report.csv \\
  --min-observations 100
```

The report separates strategy totals from spread, volatility, tick-activity and WAT-session groups. Strategy totals include all completed trades; regime attribution excludes trades without a ready prior snapshot. Thresholds use only observations before each tick. See [docs/REGIME_EXPERIMENT.md](docs/REGIME_EXPERIMENT.md) for definitions and validation safeguards.

The closed-candle sniper pipeline requires at least 120 completed M15 bars for a stable EMA50 context. Each M5 decision uses only M5 candles closed by that timestamp and M15 candles whose close timestamps are no later than the M5 close. The strategy is M15 EMA20/EMA50 trend alignment plus a completed M5 close beyond the preceding 20-bar range with an impulse body of at least 0.60 ATR. It uses a 1 ATR initial stop and 1.8R target. These are research parameters, not evidence of an edge.

Build candles from a normalized tick file with an explicit exclusive data-end timestamp so an incomplete final candle is never treated as closed:

```bash
python examples/build_ohlc_from_ticks.py xauusd_ticks.csv \\
  --price-field bid \\
  --end-time-ms 1796342400000 \\
  --m5-output m5_closed.csv \\
  --m15-output m15_closed.csv
```

Run the integrated sniper replay with three CSVs (tick Bid/Ask, M5 OHLC, M15 OHLC):

```bash
python examples/run_sniper_backtest.py broker_ticks.csv m5_closed.csv m15_closed.csv \\
  --value-per-price-unit-per-lot 100 \\
  --opening-fee-per-lot 15 \\
  --slippage-per-side 0.02 \\
  --lots 0.01
```

OHLC files require `time_msc,open,high,low,close`; `time_msc` must represent the candle **close** time in Unix milliseconds. For a phone-only workflow, open **Actions → Run M5 M15 sniper research replay**, enter a UTC date range of up to seven calendar days, and download the generated artifact (kept for seven days). This downloads Dukascopy proxy ticks; it does not connect to BtcDana.

The integrated runner enforces 13:00–17:00 WAT, a maximum of three entries per WAT day, a 1% maximum estimated risk per trade, a 2% daily equity drawdown lock, a $1.25 net break-even trigger and the $50 daily equity profit lock. Risk is estimated from stop distance, configured adverse slippage, and fees. If the broker's minimum lot exceeds the risk budget, the signal is rejected; the engine does not reduce the stop or force a trade. It still needs broker-matched tick data and an unseen out-of-sample period. No real broker tick dataset is currently committed, so the repository does not yet contain a verified profitability result.

## Next validation milestone

Run the read-only MT5 specification diagnostic, then collect broker-specific XAUUSD ticks, calibrate spread/slippage on training data only, and validate the frozen configuration on a later unseen period. Only after this should strategy entry logic be integrated and compared against the $10-to-$50 daily challenge.


## Current SILENT RAPID research programme

**Official rules:** XAUUSD, BTCDana broker reference, $10 starting balance once, $30 net new profit per eligible trading day, fixed 0.01 lot (1 oz exposure at the assumed 100 oz standard contract), 1:500 leverage, and no live execution. Primary margin is entry price / 500; $4.57 fixed margin is a separate diagnostic. Entry/exit commission, slippage, spread, stop-out and margin rejection are modelled as documented research assumptions, not independently verified broker fills. See [BROKER_ASSUMPTIONS.md](docs/BROKER_ASSUMPTIONS.md).

### Current research status

- V16.1 replay: 178 recovered 2024 sessions, all six F/G/H margin variants ended below the initial $10. H reached the $30 daily target once, then gave back most of its peak.
- Original V16 161-session parity: 27/48 missing original dates recovered; 21 remain missing. Exact parity has not been claimed.
- V13.4: source-derived causal M5/M15 feature builder and frozen A–E/CONTROL replay engine are implemented. The saved Colab baseline achieved only 0–2 $30 target days out of 245 for each candidate/margin variant; none passed the full challenge. Independent replay is pending recovered data.
- V13.4 raw development-data recovery is running through GitHub Actions; the calendar and full-day quote checks will gate the frozen replay.
- CI: 108 unit tests passed and Ruff passed on the latest verified run. This validates software behavior, not trading profitability.

### Run research from a phone

Open [SILENT RAPID controlled research dispatcher](https://github.com/Acexon1212/SILENT-RAPID-/actions/workflows/research-dispatcher.yml), choose **Run workflow**, then select a bounded task. The current dispatcher supports historical recovery (including cache-seeded resume), calendar validation, frozen V13.4/V16 replay, original 161-session V16 parity, resuming failed jobs, and the explicitly approved validation chain. Strategy sweeps, ML training, account-survival research, sequential daily-target experiments, stress testing and a consolidated dashboard are still under development.

Useful records:
- [Research progress](docs/RESEARCH_PROGRESS.md)
- [Experiment registry](docs/EXPERIMENT_REGISTRY.md)
- [Data provenance](docs/DATA_PROVENANCE.md)
- [V13.4 frozen candidate specification and saved baseline](docs/V13_4_FROZEN_CANDIDATE_SPEC.md)
- [V16.1 2024 replay results](docs/V16_2024_REPLAY_RESULTS.md)
- [Known limitations](docs/KNOWN_LIMITATIONS.md)

No causal predictive candidate has passed the original continuous $10-to-$30-every-day challenge. The V14 perfect-hindsight result is an oracle upper bound, not a predictive strategy. Do not use these research outputs for live trading.


Dispatcher update: it now also exposes the merged original V16 161-session parity replay and optional cache-seed run IDs for resuming V13 and V16 historical recovery. The parity workflow combines the 178-session base archive with the recovered original-date artifact, filters to the notebook's 161-date calendar, verifies 1,140 continuous UTC bars per date, and only then runs F/G/H.

Mobile dashboard source: [dashboard/index.html](dashboard/index.html). It is ready for GitHub Pages; Pages must first be enabled in repository Settings → Pages with Source set to GitHub Actions, then run the manual deployment workflow.