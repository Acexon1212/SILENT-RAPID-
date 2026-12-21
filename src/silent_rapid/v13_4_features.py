"""Causal V8 M5/M15 feature reconstruction for frozen V13.4 candidates."""
from __future__ import annotations

import numpy as np
import pandas as pd


SESSION_START_HOUR = 1
SESSION_END_HOUR = 20
MAX_SPREAD = 0.80


def _ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def _atr(bars: pd.DataFrame, period: int = 14) -> pd.Series:
    previous_close = bars["Close"].shift(1)
    true_range = pd.concat(
        [
            bars["High"] - bars["Low"],
            (bars["High"] - previous_close).abs(),
            (bars["Low"] - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    change = close.diff()
    gain = change.clip(lower=0)
    loss = -change.clip(upper=0)
    average_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    average_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    relative_strength = average_gain / average_loss
    value = 100 - (100 / (1 + relative_strength))
    value = value.mask((average_loss == 0) & (average_gain > 0), 100.0)
    value = value.mask((average_loss == 0) & (average_gain == 0), 50.0)
    return value


def _resample_bid(group: pd.DataFrame, minutes: int) -> pd.DataFrame:
    rule = f"{minutes}min"
    resampled = group.resample(
        rule, label="right", closed="left", origin="start_day"
    ).agg(
        Open=("BID_open", "first"),
        High=("BID_high", "max"),
        Low=("BID_low", "min"),
        Close=("BID_close", "last"),
        SourceRows=("BID_open", "count"),
    )
    return resampled.loc[resampled["SourceRows"] == minutes].drop(columns="SourceRows")


def _timeframe_features(bars: pd.DataFrame, prefix: str) -> pd.DataFrame:
    features = bars.copy()
    for period in (9, 20, 50):
        features[f"{prefix}_EMA{period}"] = _ema(features["Close"], period)
    features[f"{prefix}_ATR14"] = _atr(features, 14)
    features[f"{prefix}_RSI14"] = _rsi(features["Close"], 14)
    features[f"{prefix}_Range"] = features["High"] - features["Low"]
    if prefix == "M15":
        features[f"{prefix}_High6"] = features["High"].shift(1).rolling(6, min_periods=6).max()
        features[f"{prefix}_Low6"] = features["Low"].shift(1).rolling(6, min_periods=6).min()
        candle_range = features["M15_Range"].replace(0, np.nan)
        upper_wick = features["High"] - features[["Open", "Close"]].max(axis=1)
        features["M15_UpperWick"] = upper_wick / candle_range
        features["M15_Bearish"] = features["Close"] < features["Open"]
    return features


def build_v13_4_features(full_day: pd.DataFrame) -> pd.DataFrame:
    """Build per-day causal M5/M15 features and V13.4 SELL rejection flags.

    Input must contain timezone-aware UTC M1 BID/ASK OHLC columns and Spread.
    The full day is used for resampling and previous-activity checks. The
    returned decision frame is restricted to 01:00–19:59 UTC, matching V8.
    """
    required = {
        "BID_open", "BID_high", "BID_low", "BID_close",
        "ASK_open", "ASK_high", "ASK_low", "ASK_close", "Spread",
    }
    missing = required - set(full_day.columns)
    if missing:
        raise ValueError(f"Full-day quote frame missing columns: {sorted(missing)}")
    if not isinstance(full_day.index, pd.DatetimeIndex) or full_day.index.tz is None:
        raise ValueError("Full-day frame must use a timezone-aware DatetimeIndex")
    if str(full_day.index.tz) not in {"UTC", "utc"}:
        raise ValueError("Full-day frame index must be UTC")
    if full_day.index.has_duplicates or not full_day.index.is_monotonic_increasing:
        raise ValueError("Full-day timestamps must be unique and increasing")

    day_frames = []
    for _, day in full_day.groupby(full_day.index.date, sort=True):
        day = day.sort_index()
        if len(day) != 1440:
            raise ValueError(f"{day.index[0].date()}: expected 1440 full-day M1 rows, got {len(day)}")
        expected = pd.date_range(day.index[0].normalize(), periods=1440, freq="1min", tz="UTC")
        if not day.index.equals(expected):
            raise ValueError(f"{day.index[0].date()}: full-day timestamps are not continuous UTC M1")

        m5 = _timeframe_features(_resample_bid(day, 5), "M5")
        m15 = _timeframe_features(_resample_bid(day, 15), "M15")

        base = day.copy()
        base.index.name = None
        base["Time"] = base.index
        m5 = m5.rename(columns={key: f"M5_{key}" for key in m5.columns if not key.startswith("M5_")})
        m15 = m15.rename(columns={key: f"M15_{key}" for key in m15.columns if not key.startswith("M15_")})
        m5.index.name = "M5_BarTime"
        m15.index.name = "M15_BarTime"

        aligned = pd.merge_asof(
            base.sort_values("Time"),
            m5.reset_index().sort_values("M5_BarTime"),
            left_on="Time",
            right_on="M5_BarTime",
            direction="backward",
            tolerance=pd.Timedelta(minutes=4),
        )
        aligned = pd.merge_asof(
            aligned.sort_values("Time"),
            m15.reset_index().sort_values("M15_BarTime"),
            left_on="Time",
            right_on="M15_BarTime",
            direction="backward",
            tolerance=pd.Timedelta(minutes=14),
        )
        aligned = aligned.set_index("Time").sort_index()

        active = (day["BID_high"] > day["BID_low"]) | (day["ASK_high"] > day["ASK_low"])
        previous_active = active.shift(1, fill_value=False)
        consecutive = day.index.to_series().diff().eq(pd.Timedelta(minutes=1))
        in_session = (
            (day.index.hour >= SESSION_START_HOUR)
            & (day.index.hour < SESSION_END_HOUR)
        )
        not_final_bar = ~((day.index.hour == 19) & (day.index.minute == 59))
        spread_ok = day["Spread"].between(0, MAX_SPREAD, inclusive="both")
        aligned["Tradable8"] = (
            previous_active.to_numpy()
            & consecutive.to_numpy()
            & in_session
            & not_final_bar
            & spread_ok.to_numpy()
        )
        aligned["NewM5"] = aligned.index.isin(m5.index)
        aligned["NewM15"] = aligned.index.isin(m15.index)

        for column in ("M5_BarTime", "M15_BarTime"):
            valid_times = aligned[column].notna()
            if (aligned.loc[valid_times, column] > aligned.index[valid_times]).any():
                raise AssertionError(f"{column} contains a future bar")

        sell_rejection = (
            (aligned["M15_High"] > aligned["M15_High6"])
            & (aligned["M15_Close"] < aligned["M15_High6"])
            & (aligned["M15_UpperWick"] >= 0.40)
            & aligned["M15_Bearish"]
            & aligned["NewM15"]
            & aligned["Tradable8"]
        )
        aligned["SELL_REJECTION"] = sell_rejection.fillna(False)

        session = aligned.loc[in_session].copy()
        session["Hour"] = session.index.hour
        session["ATR5"] = session["M5_ATR14"]
        session["ATR15"] = session["M15_ATR14"]
        session["WickPct"] = session["M15_UpperWick"] * 100
        session["RangeATR"] = session["M15_Range"] / session["M15_ATR14"]
        session["RSI5"] = session["M5_RSI14"]
        session["SESSION"] = (session.index.hour >= 12) & (session.index.hour < 17)
        session["WICK60"] = session["M15_UpperWick"] * 100 >= 60
        session["WICK65"] = session["M15_UpperWick"] * 100 >= 65
        session["RANGE"] = session["M15_Range"] / session["M15_ATR14"] >= 1.0
        session["RSI"] = session["M5_RSI14"] <= 60
        session["EMA"] = (
            (session["M5_EMA9"] >= session["M5_EMA20"])
            & (session["M15_EMA9"] >= session["M15_EMA20"])
        )
        session["BELOW_EMA"] = session["M5_Close"] < session["M5_EMA20"]
        session["SESSION_WICK"] = session["SESSION"] & session["WICK60"]
        session["SESSION_RANGE"] = session["SESSION"] & session["RANGE"]
        session["SESSION_RSI"] = session["SESSION"] & session["RSI"]
        session["SESSION_EMA"] = session["SESSION"] & session["EMA"]
        session["SESSION_WICK_RSI"] = session["SESSION"] & session["WICK60"] & session["RSI"]
        session["CONTROL"] = True
        session["SELL_A"] = session["SELL_REJECTION"] & session["SESSION_EMA"]
        session["SELL_B"] = session["SELL_REJECTION"] & session["SESSION"]
        session["SELL_C"] = session["SELL_REJECTION"] & session["WICK60"]
        session["SELL_D"] = session["SELL_REJECTION"] & session["SESSION_RANGE"]
        session["SELL_E"] = session["SELL_REJECTION"] & session["BELOW_EMA"]
        session["SELL_CONTROL"] = session["SELL_REJECTION"]
        day_frames.append(session)

    if not day_frames:
        return pd.DataFrame()
    result = pd.concat(day_frames).sort_index()
    result.index.name = "DecisionTime"
    return result
