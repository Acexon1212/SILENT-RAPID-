"""Isolated EUR/USD research modules. No live execution."""
from .config import EURUSDConfig, BrokerSpecification
from .maths import pip_value_usd, required_margin_usd, affordability

__all__ = [
    "EURUSDConfig",
    "BrokerSpecification",
    "pip_value_usd",
    "required_margin_usd",
    "affordability",
]
