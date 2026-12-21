import pandas as pd

from scripts.run_v13_4_candidates import load_full_day_csv


def test_load_full_day_csv_parses_blank_timestamp_column_as_utc(tmp_path):
    path = tmp_path / "sample.csv"
    pd.DataFrame({
        "": ["2024-01-02T00:00:00+00:00", "2024-01-02T00:01:00+00:00"],
        "Date": ["2024-01-02", "2024-01-02"],
        "BID_open": [2000.0, 2000.1],
    }).to_csv(path, index=False)
    frame = load_full_day_csv(path)
    assert str(frame.index.tz) == "UTC"
    assert frame.index[0] == pd.Timestamp("2024-01-02T00:00:00Z")
    assert "Date" in frame.columns
