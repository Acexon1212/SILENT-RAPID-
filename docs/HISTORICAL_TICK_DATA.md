# Historical Bid/Ask tick acquisition

SILENT RAPID's execution replay requires timestamped Bid and Ask quotes. Candle data cannot reconstruct the sequence of quotes, spread changes, or executable-side TP/SL triggers.

## Preferred source: the intended broker's MT5 history

Use the exact broker symbol that will later be evaluated (for example, `XAUUSD`, `XAUUSD.a`, or `GOLD`). Broker symbol names and contract specifications vary. The exporter reads MT5 history only; it does not send orders.

On a Windows computer with the broker's MT5 desktop terminal installed and logged in:

1. Open MT5 and confirm the gold symbol is visible in Market Watch.
2. Install the MetaTrader5 Python package in the Python environment connected to that terminal.
3. Run the exporter for a short date range first:

```bash
python -m pip install MetaTrader5
python examples/export_mt5_ticks.py --symbol XAUUSD --from-date 2026-01-05 --to-date 2026-01-09 --output broker_ticks.csv
```

Replace `XAUUSD` with the exact symbol name used by the broker. Dates are UTC and inclusive. The script requests one UTC day at a time using MT5's `copy_ticks_range` and `COPY_TICKS_ALL`, preserves same-millisecond ticks, writes the repository's CSV schema, and stops if the broker API returns out-of-order data.

MT5 documents that `copy_ticks_range` returns tick time, Bid, Ask, Last and flags, and that Python date arguments should be timezone-aware UTC values. See the official [MQL5 reference](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py).

## Alternative: Dukascopy historical data

[Dukascopy-node's XAU/USD page](https://www.dukascopy-node.app/instrument/xauusd) advertises historical ticks. The tick stream includes both best Bid and Ask at each tick, with millisecond timestamps. Dukascopy's documented CSV fields are `timestamp,askPrice,bidPrice,askVolume,bidVolume`; the normalizer maps timestamps and prices to SILENT RAPID's schema and deliberately leaves trade volume at zero because displayed available size is not traded volume. See the [tick download guide](https://www.dukascopy-node.app/downloading-tick-data) and [CSV field specification](https://www.dukascopy-node.app/output-formats).

For phone-only access, open the repository's **Actions** tab, choose **Download XAUUSD research ticks**, enter a UTC date range of up to seven calendar days and run the workflow. Download the generated artifact from that run. It is retained for seven days. This is a free-source research convenience, not the intended broker's quote stream. Do not mix it with broker ticks or label its fills as broker-executable.

## Data-handling rules

- Keep the original raw export unchanged.
- Record broker, account server, exact symbol, date range, UTC timezone, export time and MT5 terminal version alongside each dataset.
- Do not merge feeds from different brokers into one replay.
- Do not sort a corrupt export to make it appear valid; investigate the source first.
- Repeated timestamps are allowed because distinct quote updates can share a millisecond.
- Empty days, missing periods and weekends must be reported, not filled with fabricated ticks.
- Confirm contract size, tick value, volume constraints and commission separately. Tick prices alone cannot establish account-currency P/L.
- Do not commit large private account exports or credentials to GitHub.

## Run the research pipeline

After exporting ticks, use genuine, pre-defined strategy instructions with the replay runner:

```bash
python examples/run_tick_backtest.py broker_ticks.csv strategy_instructions.csv \
  --value-per-price-unit-per-lot VERIFIED_VALUE \
  --commission-per-lot VERIFIED_ROUND_TRIP_COMMISSION \
  --slippage-per-side CALIBRATED_ADVERSE_SLIPPAGE \
  --latency-ms CALIBRATED_LATENCY
```

Then run regime attribution against the exact same tick file and the completed-trades export. Do not use a signal list as a completed-trade file. No profitability claim is valid until the costs and contract settings are verified and the frozen strategy is tested on a later unseen period.
