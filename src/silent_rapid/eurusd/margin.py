"""Margin scenario matrix and simplified margin-level stop-out diagnostics."""
from decimal import Decimal
from .maths import required_margin_usd

D = Decimal


def affordability_matrix(balance_usd: Decimal, eurusd_price: Decimal,
                         leverages=(100, 200, 500, 1000, 2000),
                         lot_sizes=("0.01", "0.02", "0.03", "0.04", "0.05",
                                    "0.06", "0.08", "0.10")) -> list[dict]:
    rows = []
    for lev in leverages:
        for lot in lot_sizes:
            lots = D(str(lot))
            margin = required_margin_usd(lots, eurusd_price, int(lev))
            rows.append({"leverage": int(lev), "lots": lots,
                         "required_margin_usd": margin,
                         "affordable": margin <= balance_usd})
    return rows


def margin_level_percent(equity_usd: Decimal, used_margin_usd: Decimal) -> Decimal:
    if used_margin_usd <= 0:
        return D("Infinity") if equity_usd >= 0 else D("-Infinity")
    return equity_usd / used_margin_usd * D("100")


def stop_out_triggered(equity_usd: Decimal, used_margin_usd: Decimal,
                       stop_out_percent: Decimal) -> bool:
    if used_margin_usd <= 0 or stop_out_percent < 0:
        raise ValueError("used margin must be positive and stop-out percent nonnegative")
    return margin_level_percent(equity_usd, used_margin_usd) <= stop_out_percent
