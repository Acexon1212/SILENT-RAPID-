import pandas as pd

from scripts.run_v13_4_candidates import json_safe, load_full_day_csv, run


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


def test_v13_4_runner_exports_all_candidates_and_filter_audit(tmp_path):
    index = pd.date_range("2024-01-02T00:00:00Z", periods=1440, freq="1min")
    frame = pd.DataFrame({
        "Date": ["2024-01-02"] * 1440,
        "BID_open": [2000.0] * 1440,
        "BID_high": [2000.1] * 1440,
        "BID_low": [1999.9] * 1440,
        "BID_close": [2000.0] * 1440,
        "ASK_open": [2000.2] * 1440,
        "ASK_high": [2000.3] * 1440,
        "ASK_low": [2000.1] * 1440,
        "ASK_close": [2000.2] * 1440,
        "Spread": [0.2] * 1440,
    }, index=index)
    dataset = tmp_path / "full_day.csv.gz"
    frame.to_csv(dataset, compression="gzip")
    output = tmp_path / "results"
    audit = run(dataset, output)
    summary = pd.read_csv(output / "summary.csv")
    filters = pd.read_csv(output / "filter_availability.csv")
    assert len(summary) == 12
    assert len(filters) == 13
    assert audit["evaluated_sessions"] == 1
    assert (output / "run_manifest.json").exists()
    assert (output / "v13_4_sell_signal_features.csv").exists()


def test_json_safe_converts_non_finite_values_to_null():
    import json
    value = {"nested": [float("nan"), float("inf"), 2.5]}
    safe = json_safe(value)
    assert safe == {"nested": [None, None, 2.5]}
    assert json.loads(json.dumps(safe, allow_nan=False)) == safe
