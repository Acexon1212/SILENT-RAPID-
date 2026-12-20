from silent_rapid.execution import ContractSpec
from silent_rapid.gate import ExecutionGate, GateConfig
from silent_rapid.microstructure import MicrostructureEngine
from silent_rapid.models import Side, Signal, Tick
from silent_rapid.slippage import SlippageEstimator


def make_gate(config=None):
    market = MicrostructureEngine(velocity_windows_seconds=(1,))
    market.update(Tick(1000, 2000.00, 2000.10))
    market.update(Tick(2000, 2000.20, 2000.30))
    return ExecutionGate(
        market, SlippageEstimator(fallback_per_side=0.01),
        ContractSpec(20.0, 0.01, 0.02), config or GateConfig(),
    )


def test_gate_blocks_when_expected_move_cannot_cover_costs():
    gate = make_gate(GateConfig(min_reward_to_cost=3.0))
    decision = gate.evaluate(Signal(Side.BUY, 0.05), now_msc=2000)
    assert not decision.allowed
    assert "INSUFFICIENT_REWARD_TO_COST" in decision.reasons


def test_gate_blocks_stale_quote():
    gate = make_gate(GateConfig(max_quote_age_ms=100))
    decision = gate.evaluate(Signal(Side.BUY, 1.0), now_msc=5000)
    assert not decision.allowed
    assert "STALE_QUOTE" in decision.reasons


def test_gate_rejects_stale_signal():
    gate = make_gate(GateConfig(max_signal_age_ms=500))
    signal = Signal(Side.BUY, 1.0, created_time_msc=1000)
    decision = gate.evaluate(signal, now_msc=2000)
    assert not decision.allowed
    assert "STALE_SIGNAL" in decision.reasons


def test_gate_rejects_late_chase_entry():
    gate = make_gate(GateConfig(max_favourable_chase_price=0.10))
    signal = Signal(
        Side.BUY, 1.0, reference_mid_price=2000.10, max_entry_drift_price=0.10
    )
    decision = gate.evaluate(signal, now_msc=2000)
    assert not decision.allowed
    assert "ENTRY_TOO_LATE" in decision.reasons
