import csv
import gzip
from datetime import datetime, timedelta, timezone

from silent_rapid.v16_data import load_v161_sessions


def test_v161_adapter_preserves_bid_ask_order_and_builds_ranked_schedules(tmp_path):
    path = tmp_path / "sample.csv.gz"
    fields = [
        "", "Date", "BID_open", "BID_close", "BID_low", "BID_high",
        "ASK_open", "ASK_close", "ASK_low", "ASK_high", "Spread",
    ]
    start = datetime(2024, 1, 2, 1, 0, tzinfo=timezone.utc)
    with gzip.open(path, "wt", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i in range(1140):
            # Small changing closes keep the prior 30/60-bar ranges positive.
            mid = 2000.0 + (i % 7) * 0.01
            stamp = (start + timedelta(minutes=i)).isoformat()
            writer.writerow({
                "": stamp,
                "Date": "2024-01-02",
                "BID_open": mid,
                "BID_close": mid + 0.005,
                "BID_low": mid - 0.02,
                "BID_high": mid + 0.02,
                "ASK_open": mid + 0.2,
                "ASK_close": mid + 0.205,
                "ASK_low": mid + 0.18,
                "ASK_high": mid + 0.22,
                "Spread": 0.2,
            })

    sessions = load_v161_sessions(path)
    assert len(sessions) == 1
    session = sessions[0]
    assert session.date == "2024-01-02"
    assert len(session.bars) == 1140
    assert session.bars[0] == [
        2000.0, 2000.02, 1999.98, 2000.005,
        2000.2, 2000.22, 2000.18, 2000.205,
    ]
    assert session.buy_entries[0] == 2000.25
    assert session.sell_entries[0] == 1999.95
    assert session.schedules[("H02", 1)][0] == 61
    assert 1139 not in session.schedules[("ALL", 1)]


def test_full_day_loader_keeps_post_2000_quotes_and_original_entry_indices(tmp_path):
    from silent_rapid.v16_data import load_v16_full_day_sessions

    path = tmp_path / "full_day.csv.gz"
    fields = [
        "", "Date", "BID_open", "BID_close", "BID_low", "BID_high",
        "ASK_open", "ASK_close", "ASK_low", "ASK_high", "Spread",
    ]
    start = datetime(2024, 1, 2, 0, 0, tzinfo=timezone.utc)
    with gzip.open(path, "wt", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i in range(1440):
            mid = 2000.0 + (i % 7) * 0.01
            stamp = (start + timedelta(minutes=i)).isoformat()
            writer.writerow({
                "": stamp,
                "Date": "2024-01-02",
                "BID_open": mid,
                "BID_close": mid + 0.005,
                "BID_low": mid - 0.02,
                "BID_high": mid + 0.02,
                "ASK_open": mid + 0.2,
                "ASK_close": mid + 0.205,
                "ASK_low": mid + 0.18,
                "ASK_high": mid + 0.22,
                "Spread": 0.2,
            })

    sessions = load_v16_full_day_sessions(path)
    assert len(sessions) == 1
    session = sessions[0]
    assert len(session.bars) == 1440
    assert session.times[0].hour == 0
    assert session.times[-1].hour == 23
    assert session.times[-1].minute == 59
    # Original full-day indexing lets 02:00 be the first H02 candidate.
    assert session.schedules[("H02", 1)][0] == 120
    assert session.schedules[("H02", 4)][0] == 165
    assert all(session.times[i].hour < 20 for i in session.schedules[("ALL", 4)])
