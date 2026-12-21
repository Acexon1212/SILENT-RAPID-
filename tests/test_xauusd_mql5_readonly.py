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
        assert not re.search(r"(?i)\\bCTrade\\b", source), f"CTrade wrapper detected in {path.name}"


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



def test_tradeWill_xauusd_probe_is_demo_only_and_read_only():
    source = (ROOT / "scripts" / "mt5_xauusd_demo_probe.py").read_text(encoding="utf-8")
    assert 'EXPECTED_SERVER = "TradewillGlobal-Server"' in source
    assert 'EXPECTED_SYMBOL = "XAUUSD"' in source
    assert "ACCOUNT_TRADE_MODE_DEMO" in source
    assert "order_calc_profit" in source
    assert "order_calc_margin" in source
    assert ".order_send(" not in source
    assert '"order_submission": "PROHIBITED"' in source
