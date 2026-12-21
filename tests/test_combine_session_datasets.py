import csv
import gzip
import json
from datetime import date, datetime, timedelta, timezone

from scripts.combine_session_datasets import build_combined


def write_session_csv(path, dates):
    fields = [
        "", "Date", "BID_open", "BID_high", "BID_low", "BID_close",
        "ASK_open", "ASK_high", "ASK_low", "ASK_close", "Spread",
    ]
    with gzip.open(path, "wt", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for day in dates:
            start = datetime.fromisoformat(f"{day}T01:00:00+00:00")
            for i in range(1140):
                mid = 2000.0 + (i % 7) * 0.01
                writer.writerow({
                    "": (start + timedelta(minutes=i)).isoformat(),
                    "Date": day,
                    "BID_open": mid, "BID_high": mid + 0.02,
                    "BID_low": mid - 0.02, "BID_close": mid + 0.005,
                    "ASK_open": mid + 0.2, "ASK_high": mid + 0.22,
                    "ASK_low": mid + 0.18, "ASK_close": mid + 0.205,
                    "Spread": 0.2,
                })


def test_combine_uses_primary_and_supplemental_for_original_calendar(tmp_path):
    primary = tmp_path / "primary.csv.gz"
    supplemental = tmp_path / "supplemental.csv.gz"
    calendar = tmp_path / "calendar.json"
    write_session_csv(primary, ["2024-01-02"])
    write_session_csv(supplemental, ["2024-01-03"])
    excluded = []
    day = date(2024, 1, 1)
    while day <= date(2024, 12, 31):
        if day.weekday() < 5 and day.isoformat() not in {"2024-01-02", "2024-01-03"}:
            excluded.append(day.isoformat())
        day += timedelta(days=1)
    calendar.write_text(json.dumps({
        "year": 2024,
        "excluded_dates": excluded,
        "expected_included_sessions": 2,
    }))
    result = build_combined(primary, supplemental, calendar, tmp_path / "out")
    assert result["included_sessions"] == 2
    assert result["total_rows"] == 2280
    assert [x["source"] for x in result["sessions"]] == ["primary_178", "targeted_recovery"]
