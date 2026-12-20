from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path


def test_ohlc_builder_uses_close_timestamps_and_drops_partial_last_bucket(tmp_path: Path):
    interval = 5 * 60 * 1000
    first_bucket = 1_800_000_000_000 // interval * interval
    ticks_path = tmp_path / "ticks.csv"
    bars_path = tmp_path / "m5.csv"
    with ticks_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time_msc", "bid", "ask", "last", "volume", "flags"])
        writer.writerow([first_bucket + 100, 100.0, 100.1, 0, 0, 0])
        writer.writerow([first_bucket + interval - 1, 102.0, 102.1, 0, 0, 0])
        writer.writerow([first_bucket + interval + 100, 101.0, 101.1, 0, 0, 0])
        writer.writerow([first_bucket + 2 * interval + 100, 103.0, 103.1, 0, 0, 0])

    end_time_msc = first_bucket + 2 * interval + 1_000
    subprocess.run(
        [
            sys.executable,
            "examples/build_ohlc_from_ticks.py",
            str(ticks_path),
            "--price-field", "bid",
            "--end-time-ms", str(end_time_msc),
            "--m5-output", str(bars_path),
            "--m15-output", str(tmp_path / "m15.csv"),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    with bars_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2
    assert int(rows[0]["time_msc"]) == first_bucket + interval
    assert float(rows[0]["open"]) == 100.0
    assert float(rows[0]["high"]) == 102.0
    assert float(rows[0]["low"]) == 100.0
    assert float(rows[0]["close"]) == 102.0
    assert int(rows[1]["time_msc"]) == first_bucket + 2 * interval
