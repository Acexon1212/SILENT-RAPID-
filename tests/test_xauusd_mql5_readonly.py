from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
MQL5_FILES = (
    ROOT / "mt5" / "SilentRapidXAUUSDSignalMonitor.mq5",
    ROOT / "mt5" / "InspectXauUsdSpecification.mq5",
)
ORDER_API = re.compile(
    r"(?i)\b(?:OrderSend(?:Async)?|CTrade|PositionOpen|PositionModify|"
    r"PositionClose|OrderDelete|OrderModify|OrderClose|Buy|Sell)\s*(?:\.|\()"
)


def test_xauusd_preparation_sources_are_read_only():
    for path in MQL5_FILES:
        source = path.read_text(encoding="utf-8")
        assert not ORDER_API.search(source), f"Order API detected in {path.name}"


def test_xauusd_signal_monitor_has_demo_and_symbol_allowlist():
    source = MQL5_FILES[0].read_text(encoding="utf-8")
    assert 'InpAllowedServer = "TradewillGlobal-Server"' in source
    assert 'InpSymbol = "XAUUSD"' in source
    assert "ACCOUNT_TRADE_MODE_DEMO" in source
    assert "READ ONLY / NO ORDERS" in source


def test_xauusd_diagnostic_refuses_wrong_account_or_symbol():
    source = MQL5_FILES[1].read_text(encoding="utf-8")
    assert 'expectedServer = "TradewillGlobal-Server"' in source
    assert "ACCOUNT_TRADE_MODE_DEMO" in source
    assert '_Symbol != "XAUUSD"' in source
    assert 'accountCurrency != "USD"' in source
    assert "OrderCalcProfit" in source
    assert "OrderCalcMargin" in source
