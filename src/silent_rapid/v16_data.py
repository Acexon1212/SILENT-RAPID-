"""Load the verified V16.1 XAUUSD M1 BID/ASK CSV without third-party dependencies."""
from __future__ import annotations

import csv
import gzip
import math
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from silent_rapid.v16_replay import AccountConfig, Session, build_ranked_schedules

REQUIRED_COLUMNS = {
    "Date", "BID_open", "BID_close", "BID_low", "BID_high",
    "ASK_open", "ASK_close", "ASK_low", "ASK_high", "Spread",
}
SESSION_ROWS = 1_140


def load_v161_sessions(
    csv_gz_path: str | Path,
    config: AccountConfig = AccountConfig(),
) -> list[Session]:
    """Build sessions exactly as V16 cell 55 Stage 5 + sample16 did.

    The source CSV contains the 01:00–19:59 UTC session window only.
    The first eligible index is >=61, so the omitted 00:59 quote cannot
    affect any selected entry. Missing dates are not synthesized.
    """
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    with gzip.open(csv_gz_path, "rt", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or ())
        time_column = "Unnamed: 0" if "Unnamed: 0" in fields else "" if "" in fields else None
        if time_column is None:
            raise ValueError("Historical CSV missing its timestamp/index column")
        missing = REQUIRED_COLUMNS - fields
        if missing:
            raise ValueError(f"Historical CSV missing columns: {sorted(missing)}")
        for row in reader:
            row["_timestamp"] = row[time_column]
            grouped[row["Date"]].append(row)

    sessions: list[Session] = []
    for date in sorted(grouped):
        rows = grouped[date]
        if len(rows) != SESSION_ROWS:
            raise ValueError(f"{date}: expected {SESSION_ROWS} rows, got {len(rows)}")

        times = [datetime.fromisoformat(row["_timestamp"]) for row in rows]
        expected_start = datetime.fromisoformat(f"{date}T01:00:00+00:00")
        if times[0] != expected_start or times[-1] != expected_start + timedelta(minutes=SESSION_ROWS - 1):
            raise ValueError(f"{date}: unexpected session boundaries")
        if any(times[i] - times[i - 1] != timedelta(minutes=1) for i in range(1, len(times))):
            raise ValueError(f"{date}: one-minute timestamp gap or duplicate")

        bars: list[list[float]] = []
        spreads: list[float] = []
        bid_high: list[float] = []
        bid_low: list[float] = []
        eligible: list[int] = []
        previous_active = False

        for i, row in enumerate(rows):
            bid_open = float(row["BID_open"])
            bid_close = float(row["BID_close"])
            low_bid = float(row["BID_low"])
            high_bid = float(row["BID_high"])
            ask_open = float(row["ASK_open"])
            ask_close = float(row["ASK_close"])
            low_ask = float(row["ASK_low"])
            high_ask = float(row["ASK_high"])
            spread = float(row["Spread"])
            values = (bid_open, high_bid, low_bid, bid_close,
                      ask_open, high_ask, low_ask, ask_close, spread)
            if not all(math.isfinite(value) for value in values):
                raise ValueError(f"{date} row {i}: non-finite quote")
            if high_bid < max(bid_open, bid_close) or low_bid > min(bid_open, bid_close) or low_bid <= 0:
                raise ValueError(f"{date} row {i}: invalid BID OHLC")
            if high_ask < max(ask_open, ask_close) or low_ask > min(ask_open, ask_close) or low_ask <= 0:
                raise ValueError(f"{date} row {i}: invalid ASK OHLC")
            if spread < -1e-9 or ask_close < bid_close - 1e-9:
                raise ValueError(f"{date} row {i}: crossed/invalid quote")
            if abs(spread - (ask_open - bid_open)) > 1e-6:
                raise ValueError(f"{date} row {i}: opening spread mismatch")

            bars.append([bid_open, high_bid, low_bid, bid_close,
                         ask_open, high_ask, low_ask, ask_close])
            spreads.append(spread)
            bid_high.append(high_bid)
            bid_low.append(low_bid)

            if i > 0 and previous_active and -1e-9 <= spread <= config.max_spread + 1e-9:
                eligible.append(i)

            previous_active = (high_bid > low_bid) or (high_ask > low_ask)

        # The source deliberately disallows entries on the final session bar.
        if eligible and eligible[-1] == SESSION_ROWS - 1:
            eligible.pop()

        schedules = build_ranked_schedules(times, bid_high, bid_low, eligible)
        sessions.append(
            Session(
                date=date,
                bars=bars,
                times=times,
                spreads=spreads,
                buy_entries=[bar[4] + config.entry_slippage for bar in bars],
                sell_entries=[bar[0] - config.entry_slippage for bar in bars],
                schedules=schedules,
            )
        )

    return sessions



def load_v16_full_day_sessions(
    csv_gz_path: str | Path,
    config: AccountConfig = AccountConfig(),
) -> list[Session]:
    """Load 00:00–23:59 UTC quotes while allowing entries only 01:00–19:59.

    This mirrors V16 notebook cell 55: the complete 1,440-row day remains in
    the execution path, while entry eligibility is restricted to the original
    01:00–20:00 UTC window. Keeping post-20:00 quotes is essential because an
    open position may exit later in the same UTC day.
    """
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    with gzip.open(csv_gz_path, "rt", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or ())
        time_column = "Unnamed: 0" if "Unnamed: 0" in fields else "" if "" in fields else None
        if time_column is None:
            raise ValueError("Historical CSV missing its timestamp/index column")
        missing = REQUIRED_COLUMNS - fields
        if missing:
            raise ValueError(f"Historical CSV missing columns: {sorted(missing)}")
        for row in reader:
            row["_timestamp"] = row[time_column]
            grouped[row["Date"]].append(row)

    sessions: list[Session] = []
    for date in sorted(grouped):
        rows = grouped[date]
        if len(rows) != 1_440:
            raise ValueError(f"{date}: expected 1440 full-day rows, got {len(rows)}")

        times = [datetime.fromisoformat(row["_timestamp"]) for row in rows]
        expected_start = datetime.fromisoformat(f"{date}T00:00:00+00:00")
        if times[0] != expected_start or times[-1] != expected_start + timedelta(minutes=1_439):
            raise ValueError(f"{date}: unexpected full-day boundaries")
        if any(times[i] - times[i - 1] != timedelta(minutes=1) for i in range(1, len(times))):
            raise ValueError(f"{date}: one-minute timestamp gap or duplicate")

        bars: list[list[float]] = []
        spreads: list[float] = []
        bid_high: list[float] = []
        bid_low: list[float] = []
        eligible: list[int] = []
        previous_active = False

        for i, row in enumerate(rows):
            bid_open = float(row["BID_open"])
            bid_close = float(row["BID_close"])
            low_bid = float(row["BID_low"])
            high_bid = float(row["BID_high"])
            ask_open = float(row["ASK_open"])
            ask_close = float(row["ASK_close"])
            low_ask = float(row["ASK_low"])
            high_ask = float(row["ASK_high"])
            spread = float(row["Spread"])
            values = (bid_open, high_bid, low_bid, bid_close,
                      ask_open, high_ask, low_ask, ask_close, spread)
            if not all(math.isfinite(value) for value in values):
                raise ValueError(f"{date} row {i}: non-finite quote")
            if high_bid < max(bid_open, bid_close) or low_bid > min(bid_open, bid_close) or low_bid <= 0:
                raise ValueError(f"{date} row {i}: invalid BID OHLC")
            if high_ask < max(ask_open, ask_close) or low_ask > min(ask_open, ask_close) or low_ask <= 0:
                raise ValueError(f"{date} row {i}: invalid ASK OHLC")
            if spread < -1e-9 or ask_close < bid_close - 1e-9:
                raise ValueError(f"{date} row {i}: crossed/invalid quote")
            if abs(spread - (ask_open - bid_open)) > 1e-6:
                raise ValueError(f"{date} row {i}: opening spread mismatch")

            bars.append([bid_open, high_bid, low_bid, bid_close,
                         ask_open, high_ask, low_ask, ask_close])
            spreads.append(spread)
            bid_high.append(high_bid)
            bid_low.append(low_bid)

            in_entry_window = 1 <= times[i].hour < 20
            not_final_entry_bar = not (times[i].hour == 19 and times[i].minute == 59)
            if (
                i > 0
                and previous_active
                and in_entry_window
                and not_final_entry_bar
                and -1e-9 <= spread <= config.max_spread + 1e-9
            ):
                eligible.append(i)

            previous_active = (high_bid > low_bid) or (high_ask > low_ask)

        schedules = build_ranked_schedules(times, bid_high, bid_low, eligible)
        sessions.append(
            Session(
                date=date,
                bars=bars,
                times=times,
                spreads=spreads,
                buy_entries=[bar[4] + config.entry_slippage for bar in bars],
                sell_entries=[bar[0] - config.entry_slippage for bar in bars],
                schedules=schedules,
            )
        )

    return sessions
