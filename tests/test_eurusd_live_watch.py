from datetime import datetime, timezone

from silent_rapid.eurusd import archive
from scripts.eurusd_live_watch import completed_hours, inspect_hour


def test_completed_hours_excludes_current_partial_hour():
    now = datetime(2026, 12, 21, 12, 37, tzinfo=timezone.utc)
    assert completed_hours(now, 3) == [
        datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 21, 11, 0, tzinfo=timezone.utc),
    ]


def test_completed_hours_rejects_naive_datetime():
    try:
        completed_hours(datetime(2026, 12, 21, 12, 0), 1)
    except ValueError as exc:
        assert "timezone-aware" in str(exc)
    else:
        raise AssertionError("naive datetime should be rejected")


def test_inspect_hour_records_missing_hour(monkeypatch, tmp_path):
    monkeypatch.setattr(archive, "download_hour", lambda *args, **kwargs: None)
    # Patch the imported function used by the watcher as well.
    import scripts.eurusd_live_watch as watcher
    monkeypatch.setattr(watcher, "download_hour", lambda *args, **kwargs: None)
    result = inspect_hour(
        datetime(2026, 12, 21, 11, 0, tzinfo=timezone.utc),
        tmp_path,
    )
    assert result["archive_status"] == "MISSING_HTTP_404"
    assert result["tick_validation"] == "MISSING_DATA"
    assert result["tick_count"] == 0


def test_completed_hours_rejects_invalid_count():
    now = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)
    for count in (0, 25):
        try:
            completed_hours(now, count)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid hour count should be rejected")
