from scripts.run_v16_161_full_day import NOTEBOOK_BASELINE


def test_original_notebook_v16_aggregate_baseline_is_frozen():
    assert NOTEBOOK_BASELINE == {
        "F": {"final": 4.45, "trades": 3, "wins": 0, "losses": 3},
        "G": {"final": 3.88, "trades": 44, "wins": 10, "losses": 34},
        "H": {"final": 2.30, "trades": 2, "wins": 0, "losses": 2},
    }



def test_trade_export_enriches_entry_exit_timestamps_and_prices():
    from datetime import datetime, timedelta, timezone

    from scripts.run_v16_161_full_day import enrich_trade_rows
    from silent_rapid.v16_replay import AccountConfig, CANDIDATES, Session

    start = datetime(2024, 1, 2, 0, 0, tzinfo=timezone.utc)
    times = [start + timedelta(minutes=i) for i in range(1440)]
    bars = [
        [2000.0, 2001.0, 1999.0, 2000.5, 2000.2, 2001.2, 1999.2, 2000.7]
        for _ in range(1440)
    ]
    session = Session(
        "2024-01-02", bars, times, [0.2] * 1440,
        [2000.25] * 1440, [1999.95] * 1440, {},
    )
    trade = {
        "date": "2024-01-02", "entry_index": 120, "exit_index": 125,
        "side": "SELL", "before": 10.0, "required": 5.5, "spread": 0.2,
        "stop": 1.5, "net_target": 30.0, "profit": -1.85, "after": 8.15,
        "exit_reason": "SL", "ambiguous": False,
    }
    rows = enrich_trade_rows([trade], [session], CANDIDATES["F"], AccountConfig())
    assert rows[0]["entry_time_utc"] == times[120].isoformat()
    assert rows[0]["exit_time_utc"] == times[125].isoformat()
    assert rows[0]["entry_price"] == 1999.95
    assert rows[0]["modeled_exit_price"] == 2001.45
    assert rows[0]["effective_stop_distance"] == 1.5
    assert rows[0]["effective_target_distance"] == 30.35
