from datetime import date
import importlib.util
from pathlib import Path


def test_mt5_exporter_date_parser_accepts_iso_date():
    path = Path(__file__).parents[1] / "examples" / "export_mt5_ticks.py"
    spec = importlib.util.spec_from_file_location("export_mt5_ticks", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    assert module._parse_date("2026-01-05") == date(2026, 1, 5)


def test_mt5_exporter_date_parser_rejects_non_iso_date():
    path = Path(__file__).parents[1] / "examples" / "export_mt5_ticks.py"
    spec = importlib.util.spec_from_file_location("export_mt5_ticks", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    try:
        module._parse_date("05/01/2026")
    except Exception as exc:
        assert "YYYY-MM-DD" in str(exc)
    else:
        raise AssertionError("Non-ISO date should be rejected")
