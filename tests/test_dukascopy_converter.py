import csv
import importlib.util
from pathlib import Path

import pytest


def _load_converter():
    path = Path(__file__).parents[1] / "examples" / "convert_dukascopy_ticks.py"
    spec = importlib.util.spec_from_file_location("convert_dukascopy_ticks", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_converter_maps_bid_ask_and_preserves_same_millisecond_ticks(tmp_path):
    source = tmp_path / "raw.csv"
    destination = tmp_path / "normalized.csv"
    source.write_text(
        "timestamp,askPrice,bidPrice,askVolume,bidVolume\n"
        "1000,100.2,100.1,0.4,0.5\n"
        "1000,100.3,100.1,0.6,0.7\n",
        encoding="utf-8",
    )

    count, last = _load_converter().convert(source, destination)

    with destination.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert count == 2
    assert last == 1000
    assert len(rows) == 2
    assert rows[0]["bid"] == "100.1"
    assert rows[0]["ask"] == "100.2"
    assert rows[0]["volume"] == "0"


def test_converter_rejects_out_of_order_ticks(tmp_path):
    source = tmp_path / "raw.csv"
    destination = tmp_path / "normalized.csv"
    source.write_text(
        "timestamp,askPrice,bidPrice\n"
        "2000,100.2,100.1\n"
        "1000,100.2,100.1\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Out-of-order"):
        _load_converter().convert(source, destination)
