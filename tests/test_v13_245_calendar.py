import json
import lzma
import struct

from scripts.build_v13_245_calendar import build_calendar


def write_day(cache, day, *, active=True, session_only=False):
    for side, offset in (("BID", 0), ("ASK", 200)):
        records = []
        for minute in (range(480, 1080) if session_only else range(1440)):
            seconds = minute * 60
            open_ = 2_000_000 + offset
            close = open_ + (5 if active else 0)
            low = open_ - (20 if active else 0)
            high = open_ + (20 if active else 0)
            records.append(struct.pack(">6I", seconds, open_, close, low, high, 1))
        (cache / f"{day}_{side}.bi5").write_bytes(lzma.compress(b"".join(records)))


def test_reconstruct_v13_245_calendar_from_600_row_sessions(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    write_day(cache, "2024-01-01", active=True)
    write_day(cache, "2024-01-02", active=False)
    write_day(cache, "2024-01-03", active=True, session_only=True)
    write_day(cache, "2024-01-04", active=True)
    spec = {
        "date_range": {"start_inclusive": "2024-01-01", "end_inclusive": "2024-01-05"},
        "weekday_dates_expected": 5,
        "original_v2_complete_sessions": 4,
        "original_v5_inactive_dates": ["2024-01-02"],
        "expected_inactive_sessions": 1,
        "expected_final_v13_development_sessions": 3,
        "original_v5_first_timestamp_utc": "2024-01-01T08:00:00+00:00",
        "original_v5_last_timestamp_utc": "2024-01-04T17:59:00+00:00",
    }
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec))
    manifest = build_calendar(cache, spec_path, tmp_path / "out")
    assert manifest["calendar_rule_match"] is True
    assert manifest["full_day_quotes_complete_for_all_included"] is False
    assert manifest["full_day_missing_included_dates"] == ["2024-01-03"]
    assert manifest["included_dates"] == ["2024-01-01", "2024-01-03", "2024-01-04"]
    assert manifest["inactive_dates"] == ["2024-01-02"]
    assert manifest["weekday_dates_requested"] == 5
