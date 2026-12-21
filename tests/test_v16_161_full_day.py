from datetime import datetime, timedelta, timezone

from scripts.run_v16_161_full_day import NOTEBOOK_BASELINE


def test_original_notebook_v16_aggregate_baseline_is_frozen():
    assert NOTEBOOK_BASELINE == {
        "F": {"final": 4.45, "trades": 3, "wins": 0, "losses": 3},
        "G": {"final": 3.88, "trades": 44, "wins": 10, "losses": 34},
        "H": {"final": 2.30, "trades": 2, "wins": 0, "losses": 2},
    }
