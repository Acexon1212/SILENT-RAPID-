import json
import lzma
import struct
from datetime import date

import requests

from scripts.recover_v16_2024 import fetch_one


def test_v16_bi5_download_writes_http_provenance_and_checksum(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    cache.mkdir()
    raw_rows = b"".join(
        struct.pack(">6I", seconds, 2_000_000, 2_000_005, 1_999_980, 2_000_020, 1)
        for seconds in (0, 60, 120)
    )
    payload = lzma.compress(raw_rows)

    class Response:
        status_code = 200
        content = payload
        headers = {
            "Date": "Mon, 21 Dec 2026 00:00:00 GMT",
            "Last-Modified": "Sun, 20 Dec 2026 00:00:00 GMT",
            "ETag": '"v16-source-etag"',
            "Content-Length": str(len(payload)),
            "Content-Type": "application/octet-stream",
        }

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Response())
    result = fetch_one(date(2024, 1, 2), "BID", cache, attempts=1, timeout=(1, 1))
    assert result[2] == "DOWNLOADED"
    assert result[5] == Response.headers["Date"]
    assert result[6] == Response.headers["Last-Modified"]
    assert result[7] == Response.headers["ETag"]
    sidecar = cache / "2024-01-02_BID.bi5.meta.json"
    metadata = json.loads(sidecar.read_text())
    assert metadata["file_sha256"] == result[10]
    assert metadata["availability_caveat"].startswith("HTTP Date/Last-Modified")


def test_v16_bi5_cached_file_reuses_metadata_without_network(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    cache.mkdir()
    raw_rows = b"".join(
        struct.pack(">6I", seconds, 2_000_000, 2_000_005, 1_999_980, 2_000_020, 1)
        for seconds in (0, 60, 120)
    )
    payload = lzma.compress(raw_rows)
    target = cache / "2024-01-02_BID.bi5"
    target.write_bytes(payload)
    (cache / "2024-01-02_BID.bi5.meta.json").write_text(json.dumps({
        "retrieved_at_utc": "2026-12-21T00:00:00+00:00",
        "http_date": "Mon, 21 Dec 2026 00:00:00 GMT",
        "last_modified": "Sun, 20 Dec 2026 00:00:00 GMT",
        "etag": '"cached-etag"',
        "content_length": str(len(payload)),
        "content_type": "application/octet-stream",
        "file_sha256": "test-hash",
    }))
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("network should not be called")))
    result = fetch_one(date(2024, 1, 2), "BID", cache, attempts=1, timeout=(1, 1))
    assert result[2] == "CACHED"
    assert result[7] == '"cached-etag"'
    assert result[10] == "test-hash"
