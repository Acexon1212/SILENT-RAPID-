from datetime import datetime, timedelta, timezone

from silent_rapid.v16_replay import AccountConfig, Session
from scripts.analyze_v16_opportunities import causal_features, opportunity_rows


def make_session(bars):
    n=len(bars)
    times=[datetime(2024,1,2,1,0,tzinfo=timezone.utc)+timedelta(minutes=i) for i in range(n)]
    spreads=[0.2]*n
    schedules={("H15",2):[],("H02",4):[0],("ALL",4):[0]}
    return Session("2024-01-02",bars,times,spreads,
                   [r[4]+0.05 for r in bars],
                   [r[0]-0.05 for r in bars],schedules)


def test_sell_opportunity_uses_ask_for_forward_mfe_and_mae():
    bars=[
        [100,100,100,100,100.2,100.2,100.2,100.2],
        [99,99,98,98.5,99.2,100.0,97.0,98.5],
        [98,98,97,97.5,98.2,99.0,96.0,97.5],
    ]
    rows=opportunity_rows([make_session(bars)],AccountConfig())
    h=next(row for row in rows if row["candidate"]=="H")
    assert h["status"]=="ANALYZED"
    assert h["mfe_until_first_exit"]==3.95
    assert h["mae_until_first_exit"]==0.25
    assert h["mfe_remaining_session"]==3.95
    assert h["mae_remaining_session"]==0.25
    assert h["forward_labels_are_not_features"] is True


def test_same_bar_stop_and_target_is_conservatively_ambiguous():
    bars=[
        [100,100,100,100,100.2,100.2,100.2,100.2],
        [100,135,60,100,100.2,135.0,60.0,100],
    ]
    rows=opportunity_rows([make_session(bars)],AccountConfig())
    h=next(row for row in rows if row["candidate"]=="H")
    assert h["first_threshold_outcome"]=="AMBIGUOUS_STOP_FIRST"
    assert h["intrabar_ambiguous"] is True



def test_causal_features_ignore_current_and_future_bars():
    bars = []
    for i in range(70):
        close = 100.0 + i * 0.1
        bars.append([
            close - 0.05, close + 0.2, close - 0.2, close,
            close + 0.15, close + 0.3, close - 0.1, close + 0.15,
        ])
    original = make_session(bars)
    changed_bars = [row[:] for row in bars]
    for i in range(64, len(changed_bars)):
        changed_bars[i] = [9000, 9999, 1, 9000, 9000.2, 9999.2, 1.2, 9000.2]
    changed = make_session(changed_bars)

    before = causal_features(original, 64)
    after = causal_features(changed, 64)

    assert before == after
    assert before["prior_return_60"] is not None
    assert before["prior_bar_count"] == 61
