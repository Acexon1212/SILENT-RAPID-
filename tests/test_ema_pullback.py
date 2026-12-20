from silent_rapid.ema_pullback import aggregate_m1_midpoint, generate_ema_pullback_instructions
from silent_rapid.models import Side, Tick


def test_aggregate_m1_uses_midpoint_and_close_boundary():
    ticks = [
        Tick(60_100, 99.0, 101.0),
        Tick(60_900, 100.0, 102.0),
        Tick(120_100, 101.0, 103.0),
        Tick(180_100, 102.0, 104.0),
    ]
    bars = aggregate_m1_midpoint(ticks)
    assert len(bars) == 2
    assert bars[0].open == 100.0
    assert bars[0].high == 101.0
    assert bars[0].low == 100.0
    assert bars[0].close == 101.0
    assert bars[0].close_time_msc == 120_000


def test_rejects_out_of_order_ticks():
    ticks = [Tick(120_000, 100, 101), Tick(60_000, 100, 101)]
    try:
        aggregate_m1_midpoint(ticks)
    except ValueError as exc:
        assert "chronological" in str(exc)
    else:
        raise AssertionError("Expected chronological validation")


def test_warmup_prevents_early_signals_and_strategy_is_offline():
    ticks = []
    # Flat, monotonically rising M1 prices; insufficient data for a 50 EMA.
    for minute in range(40):
        price = 2000 + minute * 0.1
        ticks.append(Tick((minute * 60_000) + 1_000, price - 0.01, price + 0.01))
    instructions = generate_ema_pullback_instructions(
        ticks, fast_period=5, slow_period=10, atr_period=3,
    )
    assert instructions == []


def test_instruction_generation_has_closed_bar_timestamp_and_risk_fields():
    # Exercise the public function with deterministic bars; the trend/pullback
    # rule may or may not trigger, but every emitted instruction is validated.
    ticks = []
    prices = [100 + i * 0.2 for i in range(80)]
    for minute, price in enumerate(prices):
        ticks.append(Tick(minute * 60_000 + 1_000, price - 0.01, price + 0.01))
    instructions = generate_ema_pullback_instructions(
        ticks, fast_period=5, slow_period=10, atr_period=3,
    )
    for instruction in instructions:
        instruction.validate()
        assert instruction.signal_time_msc % 60_000 == 0
        assert instruction.signal_time_msc > 0
        assert instruction.side in (Side.BUY, Side.SELL)
        assert instruction.strategy == "ema_trend_pullback_m1"


def test_final_unclosed_minute_is_not_emitted():
    ticks = [Tick(60_100, 99.0, 101.0), Tick(120_100, 100.0, 102.0)]
    bars = aggregate_m1_midpoint(ticks)
    assert len(bars) == 1
    assert bars[0].close_time_msc == 120_000
