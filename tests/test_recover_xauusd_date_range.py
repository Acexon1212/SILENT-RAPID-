import lzma
import struct
from datetime import date

from scripts.recover_xauusd_date_range import validate_bi5, recover


def test_validate_bi5_accepts_sorted_minute_records_and_rejects_bad_time():
    rows = b"".join(
        struct.pack(">6I", i * 60, 2_000_000, 2_000_005, 1_999_980, 2_000_020, 1)
        for i in range(3)
    )
    assert validate_bi5(lzma.compress(rows)) == 3
    bad = struct.pack(">6I", 61, 2_000_000, 2_000_005, 1_999_980, 2_000_020, 1)
    try:
        validate_bi5(lzma.compress(bad))
    except ValueError:
        pass
    else:
        raise AssertionError("non-minute BI5 timestamp must be rejected")


def test_recovery_reuses_cached_bid_ask_files_without_network(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    rows = b"".join(
        struct.pack(">6I", i * 60, 2_000_000, 2_000_005, 1_999_980, 2_000_020, 1)
        for i in range(1440)
    )
    payload = lzma.compress(rows)
    (cache / "2024-01-01_BID.bi5").write_bytes(payload)
    (cache / "2024-01-01_ASK.bi5").write_bytes(payload)
    summary = recover(
        date(2024, 1, 1), date(2024, 1, 1),
        cache, tmp_path / "out", workers=1, attempts=1, timeout=(1, 1),
    )
    assert summary["dates_with_both_valid_raw_files"] == 1
    assert summary["cache_file_count"] == 2
    assert summary["sidecar_metadata_count"] == 0
