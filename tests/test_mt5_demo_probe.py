from types import SimpleNamespace

import pytest

from scripts.mt5_demo_probe import EXPECTED_SERVER, validate_demo_identity


def account(**overrides):
    fields = {
        "login": 123456,
        "server": EXPECTED_SERVER,
        "trade_mode": 0,
        "trade_allowed": True,
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


def test_accepts_exact_demo_identity():
    validate_demo_identity(account(), 123456, EXPECTED_SERVER, 0)


@pytest.mark.parametrize(
    "value,login,server,mode",
    [
        (None, 123456, EXPECTED_SERVER, 0),
        (account(login=999999), 123456, EXPECTED_SERVER, 0),
        (account(server="Other-Server"), 123456, EXPECTED_SERVER, 0),
        (account(trade_mode=2), 123456, EXPECTED_SERVER, 0),
        (account(trade_allowed=False), 123456, EXPECTED_SERVER, 0),
    ],
)
def test_rejects_nonmatching_or_unsafe_account(value, login, server, mode):
    with pytest.raises(RuntimeError):
        validate_demo_identity(value, login, server, mode)


def test_rejects_any_server_other_than_fixed_allowlist():
    with pytest.raises(RuntimeError):
        validate_demo_identity(account(), 123456, "Tradewill-Live", 0)
