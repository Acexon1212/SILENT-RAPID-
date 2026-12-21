import gzip
import pandas as pd

from scripts.recover_xauusd_tick_mirror import aggregate_tick_file


def test_tick_aggregation_keeps_filtered_timestamps_aligned(tmp_path):
    path = tmp_path / "ticks.csv.gz"
    rows = [
        "timestamp,ask,bid,ask_volume,bid_volume",
        "2025-12-22 23:59:59.900,2000.20,2000.00,0.1,0.1",
        "2025-12-23 08:00:00.100,2000.30,2000.10,0.1,0.1",
        "2025-12-23 08:00:30.100,2000.50,2000.20,0.1,0.1",
        "2025-12-23 08:01:00.100,2000.40,2000.15,0.1,0.1",
    ]
    with gzip.open(path, "wt", encoding="utf-8", newline="") as handle:
        handle.write("\n".join(rows) + "\n")

    result = aggregate_tick_file(
        path,
        pd.Timestamp("2025-12-23", tz="UTC"),
        pd.Timestamp("2025-12-24", tz="UTC"),
    )

    assert len(result) == 2
    first = result.iloc[0]
    assert first["BID_open"] == 2000.10
    assert first["BID_high"] == 2000.20
    assert first["BID_low"] == 2000.10
    assert first["BID_close"] == 2000.20
    assert first["ASK_open"] == 2000.30
    assert first["ASK_high"] == 2000.50
    assert first["ASK_low"] == 2000.30
    assert first["ASK_close"] == 2000.50
    assert result.notna().all().all()


def test_tick_aggregation_returns_empty_for_no_in_range_quotes(tmp_path):
    path = tmp_path / "ticks.csv.gz"
    with gzip.open(path, "wt", encoding="utf-8", newline="") as handle:
        handle.write(
            "timestamp,ask,bid,ask_volume,bid_volume\n"
            "2025-12-22 23:59:59.900,2000.20,2000.00,0.1,0.1\n"
        )

    result = aggregate_tick_file(
        path,
        pd.Timestamp("2025-12-23", tz="UTC"),
        pd.Timestamp("2025-12-24", tz="UTC"),
    )
    assert result.empty
    assert list(result.columns) == [
        "BID_open", "BID_high", "BID_low", "BID_close",
        "ASK_open", "ASK_high", "ASK_low", "ASK_close",
    ]
