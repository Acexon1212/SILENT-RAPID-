"""Small, resumable Dukascopy hourly BI5 archive adapter.

This module downloads one UTC hour at a time and writes an integrity manifest.
It does not claim broker-execution equivalence; Dukascopy is independent data.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://datafeed.dukascopy.com/datafeed"


def _utc_hour(hour_start: datetime) -> datetime:
    if hour_start.tzinfo is None:
        raise ValueError("hour_start must be timezone-aware")
    value = hour_start.astimezone(timezone.utc)
    if value.minute or value.second or value.microsecond:
        raise ValueError("hour_start must be aligned to an hour")
    return value


def hourly_url(hour_start: datetime, instrument: str = "EURUSD") -> str:
    """Build the documented Dukascopy BI5 URL for one UTC hour."""
    if not instrument or not instrument.isalnum():
        raise ValueError("instrument must be a non-empty alphanumeric symbol")
    hour = _utc_hour(hour_start)
    return (
        f"{BASE_URL}/{instrument}/{hour.year}/"
        f"{hour.month - 1:02d}/{hour.day:02d}/{hour.hour:02d}h_ticks.bi5"
    )


def download_hour(
    hour_start: datetime,
    instrument: str = "EURUSD",
    timeout_seconds: int = 30,
) -> bytes | None:
    """Download one compressed hour; return None only for HTTP 404."""
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    url = hourly_url(hour_start, instrument)
    request = Request(url, headers={"User-Agent": "SILENT-RAPID-research/1.0"})
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            return response.read()
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise RuntimeError(f"Dukascopy returned HTTP {exc.code}") from exc
    except URLError as exc:
        raise RuntimeError(f"Dukascopy request failed: {exc.reason}") from exc


def store_hour(
    root: str | Path,
    hour_start: datetime,
    payload: bytes | None,
    instrument: str = "EURUSD",
) -> dict:
    """Store one hour atomically with a per-hour JSON integrity manifest."""
    hour = _utc_hour(hour_start)
    folder = (
        Path(root)
        / instrument
        / f"{hour.year:04d}"
        / f"{hour.month - 1:02d}"
        / f"{hour.day:02d}"
    )
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{hour.hour:02d}h_ticks"
    data_path = folder / f"{stem}.bi5"
    manifest_path = folder / f"{stem}.manifest.json"
    if payload is None:
        record = {
            "instrument": instrument,
            "hour_start_utc": hour.isoformat(),
            "source": hourly_url(hour, instrument),
            "status": "MISSING_HTTP_404",
            "compressed_bytes": 0,
            "sha256": None,
            "data_file": None,
        }
    else:
        digest = hashlib.sha256(payload).hexdigest()
        temporary = folder / f"{stem}.bi5.tmp"
        temporary.write_bytes(payload)
        temporary.replace(data_path)
        record = {
            "instrument": instrument,
            "hour_start_utc": hour.isoformat(),
            "source": hourly_url(hour, instrument),
            "status": "DOWNLOADED_UNVALIDATED",
            "compressed_bytes": len(payload),
            "sha256": digest,
            "data_file": data_path.name,
        }
    temporary_manifest = folder / f"{stem}.manifest.json.tmp"
    temporary_manifest.write_text(
        json.dumps(record, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_manifest.replace(manifest_path)
    return record
