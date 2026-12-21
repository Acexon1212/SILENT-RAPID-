from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

import pytest

from silent_rapid.eurusd.archive import download_hour, hourly_url, store_hour


def test_hourly_url_uses_utc_and_zero_based_month():
    hour = datetime(2026, 1, 2, 3, tzinfo=UTC)
    assert hourly_url(hour).endswith("/2026/00/02/03h_ticks.bi5")


def test_hourly_url_rejects_naive_or_non_hour_timestamp():
    with pytest.raises(ValueError):
        hourly_url(datetime(2026, 1, 1))
    with pytest.raises(ValueError):
        hourly_url(datetime(2026, 1, 1, 0, 1, tzinfo=UTC))


def test_download_404_is_distinct_missing_hour():
    hour = datetime(2026, 1, 1, tzinfo=UTC)
    error = HTTPError("https://example.test", 404, "missing", {}, None)
    with patch("silent_rapid.eurusd.archive.urlopen", side_effect=error):
        assert download_hour(hour) is None


def test_store_hour_writes_checksum_and_missing_manifest(tmp_path: Path):
    hour = datetime(2026, 1, 1, tzinfo=UTC)
    payload = b"compressed-fixture"
    record = store_hour(tmp_path, hour, payload)
    assert record["status"] == "DOWNLOADED_UNVALIDATED"
    assert (tmp_path / "EURUSD/2026/00/01/00h_ticks.bi5").read_bytes() == payload
    missing = store_hour(tmp_path, hour.replace(hour=1), None)
    assert missing["status"] == "MISSING_HTTP_404"
    assert missing["sha256"] is None