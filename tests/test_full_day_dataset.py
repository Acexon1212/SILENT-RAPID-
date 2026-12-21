import csv
import json
import lzma
import struct

from scripts.build_full_day_dataset import build_full_day_dataset
from silent_rapid.v16_data import load_v16_full_day_sessions


def write_bi5(path, *, ask=False):
    records = []
    for minute in range(1440):
        seconds = minute * 60
        base = 2000200 if ask else 2000000
        open_ = base + (minute % 7) * 10
        close = open_ + 5
        low = open_ - 20
        high = open_ + 20
        records.append(struct.pack(">6I", seconds, open_, close, low, high, 1))
    path.write_bytes(lzma.compress(b"".join(records)))


def test_build_full_day_from_raw_bi5_and_load_exit_bars(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    write_bi5(cache / "2024-01-02_BID.bi5")
    write_bi5(cache / "2024-01-02_ASK.bi5", ask=True)
    calendar = tmp_path / "calendar.json"
    calendar.write_text(json.dumps({
        "year": 2024,
        "included_dates": ["2024-01-02"],
        "expected_included_sessions": 1,
    }))
    output = tmp_path / "out"
    manifest = build_full_day_dataset(cache, calendar, output)
    assert manifest["included_sessions"] == 1
    assert manifest["total_rows"] == 1440
    assert manifest["sessions"][0]["rows"] == 1440

    sessions = load_v16_full_day_sessions(
        output / "xauusd_2024_m1_bid_ask_full_day_original161.csv.gz"
    )
    assert len(sessions) == 1
    assert len(sessions[0].bars) == 1440
    assert sessions[0].times[0].hour == 0
    assert sessions[0].times[-1].hour == 23
    assert sessions[0].schedules[("H02", 1)][0] == 120


def test_full_day_builder_rejects_missing_or_partial_raw_quote_files(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    write_bi5(cache / "2024-01-02_BID.bi5")
    calendar = tmp_path / "calendar.json"
    calendar.write_text(json.dumps({
        "year": 2024,
        "included_dates": ["2024-01-02"],
        "expected_included_sessions": 1,
    }))
    try:
        build_full_day_dataset(cache, calendar, tmp_path / "out")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("missing ASK cache must fail closed")
