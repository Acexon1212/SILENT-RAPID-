from datetime import datetime, timezone
from decimal import Decimal as D
import lzma
import struct
import pytest

from silent_rapid.eurusd.costs import ExecutionCosts, estimated_round_trip_cost_usd, net_pnl_after_costs
from silent_rapid.eurusd.margin import affordability_matrix, stop_out_triggered
from silent_rapid.eurusd.dukascopy import decode_bi5, validate_ticks


def test_costs_include_spread_commission_and_two_sided_slippage():
    costs = ExecutionCosts(D("1.0"), D("7"), D("0.2"))
    # 0.01 lot = $0.10/pip; costs = $0.10 + $0.04 + $0.07.
    assert estimated_round_trip_cost_usd(D("0.01"), costs) == D("0.210000")
    assert net_pnl_after_costs(D("1"), D("0.01"), costs) == D("0.790000")


def test_affordability_matrix_and_stopout():
    rows = affordability_matrix(D("10"), D("1.10"), leverages=(100, 500), lot_sizes=("0.01",))
    assert rows[0]["affordable"] is False
    assert rows[1]["affordable"] is True
    assert stop_out_triggered(D("0.50"), D("11"), D("50")) is True


def test_decode_and_validate_synthetic_format_fixture():
    # Synthetic fixture verifies parser mechanics only; it is not market data.
    record = struct.pack(">IIIff", 1000, 110005, 110000, 1.0, 1.2)
    payload = lzma.compress(record)
    hour = datetime(2026, 1, 1, tzinfo=timezone.utc)
    ticks = decode_bi5(payload, hour)
    assert len(ticks) == 1
    assert ticks[0].bid == 1.1
    assert ticks[0].ask == 1.10005
    assert validate_ticks(ticks)["status"] == "VALIDATED_BASIC"


def test_reject_corrupt_and_naive_data():
    with pytest.raises(ValueError):
        decode_bi5(b"bad", datetime(2026, 1, 1, tzinfo=timezone.utc))
    with pytest.raises(ValueError):
        decode_bi5(b"", datetime(2026, 1, 1))
