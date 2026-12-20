import csv
import gzip
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_data_manifest import build_manifest


def test_manifest_hashes_dataset_and_each_session(tmp_path):
    path = tmp_path / "quotes.csv.gz"
    fields = ["", "Date", "BID_open", "BID_high", "BID_low", "BID_close",
              "ASK_open", "ASK_high", "ASK_low", "ASK_close", "Spread"]
    start = datetime(2024, 1, 2, 1, tzinfo=timezone.utc)
    with gzip.open(path, "wt", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i in range(1140):
            stamp = (start + timedelta(minutes=i)).isoformat()
            writer.writerow({
                "": stamp, "Date": "2024-01-02",
                "BID_open": "2000", "BID_high": "2001", "BID_low": "1999", "BID_close": "2000.5",
                "ASK_open": "2000.2", "ASK_high": "2001.2", "ASK_low": "1999.2", "ASK_close": "2000.7",
                "Spread": "0.2",
            })
    manifest = build_manifest(path)
    assert manifest["row_count"] == 1140
    assert manifest["session_count"] == 1
    assert manifest["all_sessions_have_1140_rows"] is True
    assert len(manifest["dataset_file_sha256"]) == 64
    assert len(manifest["sessions"][0]["canonical_row_sha256"]) == 64
    assert manifest["first_timestamp_utc"].endswith("+00:00")
