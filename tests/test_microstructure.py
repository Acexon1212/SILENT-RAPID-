import pytest

from silent_rapid.microstructure import MicrostructureEngine
from silent_rapid.models import Tick


def test_spread_and_velocity():
    engine = MicrostructureEngine(spread_window=10, velocity_windows_seconds=(1,))
    engine.update(Tick(1000, 100.0, 100.2))
    snapshot = engine.update(Tick(2000, 101.0, 101.2))
    assert snapshot.tick.spread == pytest.approx(0.2)
    assert snapshot.velocity_price_per_second[1] == pytest.approx(1.0)
    assert snapshot.spread_median == pytest.approx(0.2)


def test_rejects_out_of_order_ticks():
    engine = MicrostructureEngine()
    engine.update(Tick(2000, 100.0, 100.2))
    with pytest.raises(ValueError):
        engine.update(Tick(1000, 100.0, 100.2))
