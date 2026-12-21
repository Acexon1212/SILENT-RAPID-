import csv
import gzip
import json
from pathlib import Path

import pytest

from scripts.merge_v16_161_recovered import expected_dates, merge_datasets


FIELDS = [
    "", "Date", "BID_open", "BID_close", "BID_low", "BID_high",
    "ASK_open", "ASK_close", "ASK_low", "ASK_high", "Spread",
]


def write_session(path: Path, day: str, bid_offset: float = 0.0):
    with gzip.open(path, "wt", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for minute in range(1140):
            hour = 1 + minute // 60
            minute_of_hour = minute % 60
            timestamp = f"{day}T{hour:02d}:{minute_of_hour:02d}:00+00:00"
            bid = 2000.0 + bid_offset
            writer.writerow({
                "": timestamp,
                "Date": day,
                "BID_open": bid,
                "BID_close": bid + 0.1,
                "BID_low": bid - 0.1,
                "BID_high": bid + 0.2,
                "ASK_open": bid + 0.2,
                "ASK_close": bid + 0.3,
                "ASK_low": bid + 0.1,
                "ASK_high": bid + 0.4,
                "Spread": 0.2,
            })


def test_merge_reconstructs_exact_expected_dates_and_hashes(tmp_path):
    base = tmp_path / "base.csv.gz"
    recovered = tmp_path / "recovered.csv.gz"
    write_session(base, "2024-01-02")
    write_session(recovered, "2024-01-04")
    calendar = tmp_path / "calendar.json"
    calendar.write_text(json.dumps({
        "manifest_id": "test-calendar",
        "start_date": "2024-01-02",
        "end_date": "2024-01-04",
        "excluded_dates": ["2024-01-03"],
        "expected_included_sessions": 2,
    }))
    output = tmp_path / "merged"
    manifest = merge_datasets(base, recovered, calendar, output)
    assert manifest["included_sessions"] == 2
    assert manifest["rows"] == 2280
    assert manifest["first_date"] == "2024-01-02"
    assert manifest["last_date"] == "2024-01-04"
    assert len(manifest["per_date_quote_hashes"]) == 2
    with gzip.open(output / "xauusd_2024_m1_bid_ask_legacy_161.csv.gz", "rt") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2280
    assert {row["Date"] for row in rows} == {"2024-01-02", "2024-01-04"}
    with (output / "data_quality_audit.csv").open() as handle:
        assert len(list(csv.DictReader(handle))) == 2


def test_merge_rejects_missing_expected_date_without_publishing_dataset(tmp_path):
    base = tmp_path / "base.csv.gz"
    recovered = tmp_path / "recovered.csv.gz"
    write_session(base, "2024-01-02")
    write_session(recovered, "2024-01-02")
    calendar = tmp_path / "calendar.json"
    calendar.write_text(json.dumps({
        "manifest_id": "test-calendar",
        "start_date": "2024-01-02",
        "end_date": "2024-01-04",
        "excluded_dates": ["2024-01-03"],
        "expected_included_sessions": 2,
    }))
    output = tmp_path / "merged"
    with pytest.raises(ValueError, match="date merge incomplete"):
        merge_datasets(base, recovered, calendar, output)
    assert not (output / "xauusd_2024_m1_bid_ask_legacy_161.csv.gz").exists()


def test_merge_rejects_conflicting_duplicate_quotes(tmp_path):
    base = tmp_path / "base.csv.gz"
    recovered = tmp_path / "recovered.csv.gz"
    write_session(base, "2024-01-02", bid_offset=0.0)
    write_session(recovered, "2024-01-02", bid_offset=1.0)
    calendar = tmp_path / "calendar.json"
    calendar.write_text(json.dumps({
        "manifest_id": "test-calendar",
        "start_date": "2024-01-02",
        "end_date": "2024-01-02",
        "excluded_dates": [],
        "expected_included_sessions": 1,
    }))
    with pytest.raises(ValueError, match="conflicting duplicate quote"):
        merge_datasets(base, recovered, calendar, tmp_path / "merged")


def test_reconstructed_original_v16_calendar_has_161_dates():
    root = Path(__file__).resolve().parents[1]
    calendar = json.loads(
        (root / "data/manifests/v16_2024_legacy_161_calendar.json").read_text()
    )
    dates = expected_dates(calendar)
    assert len(dates) == 161
    assert dates[0] >= "2024-01-01"
    assert dates[-1] <= "2024-12-31"
