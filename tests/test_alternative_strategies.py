from silent_rapid.alternative_strategies import (
    generate_support_resistance_instructions,
    generate_volatility_breakout_instructions,
)
from silent_rapid.models import Tick


def _ticks(prices):
    return [Tick(i * 60_000 + 1_000, p - 0.01, p + 0.01)
            for i, p in enumerate(prices)]


def test_alternative_generators_are_empty_during_warmup():
    ticks = _ticks([100 + i * 0.01 for i in range(20)])
    assert generate_support_resistance_instructions(
        ticks, lookback=10, atr_period=5) == []
    assert generate_volatility_breakout_instructions(
        ticks, lookback=10, atr_period=5) == []


def test_alternative_generators_validate_emitted_instructions():
    # Deterministic oscillation followed by a sharp expansion gives the
    # breakout rule a potential completed-bar trigger without lookahead.
    prices = [100 + (i % 4) * 0.05 for i in range(50)]
    prices += [100.8, 101.0, 101.2, 101.4, 101.6]
    ticks = _ticks(prices)
    for generator, strategy in (
        (generate_support_resistance_instructions, "support_resistance_rejection_m1"),
        (generate_volatility_breakout_instructions, "volatility_breakout_m1"),
    ):
        instructions = generator(ticks, lookback=10, atr_period=5)
        for item in instructions:
            item.validate()
            assert item.signal_time_msc % 60_000 == 0
            assert item.strategy == strategy


def test_rejects_invalid_parameters():
    ticks = _ticks([100 + i * 0.01 for i in range(30)])
    try:
        generate_volatility_breakout_instructions(ticks, stop_atr=0)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected parameter validation")
