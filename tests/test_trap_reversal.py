"""TrapReversal on a hand-made 5-minute day (IST, winter)."""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backtester import Backtest  # noqa: E402
from strategies.trap_reversal import TrapReversal  # noqa: E402

IST = "Asia/Kolkata"
SPREAD = 0.0001


def make_day(events):
    """Asian range 1.0990-1.1010 (06:30-10:30), then flat at 1.1000.
    events: {"HH:MM": (high, low, close)} overrides that bar (open = previous close)."""
    idx = pd.date_range("2024-01-02 05:30", "2024-01-02 20:00", freq="5min", tz=IST)
    rows, price = [], 1.1000
    for t in idx:
        hm = t.strftime("%H:%M")
        o = price
        if hm in events:
            h, l, c = events[hm]
        elif hm == "08:00":
            h, l, c = 1.1010, 1.0990, 1.1000
        else:
            h, l, c = max(o, 1.1000) + 0.00002, min(o, 1.1000) - 0.00002, 1.1000
        rows.append((o, max(h, o, c), min(l, o, c), c))
        price = c
    df = pd.DataFrame(rows, index=idx.tz_convert("UTC"), columns=["Open", "High", "Low", "Close"])
    df["Volume"] = 1.0
    for col in ("Open", "High", "Low", "Close"):
        df["Ask" + col] = df[col] + SPREAD
    return df


def run(df, **params):
    p = dict(levels="asia", block="none", min_space_rr=0, rr=2.0)
    p.update(params)
    return Backtest(df, TrapReversal, "EURUSD", interval="5m").run(p)


def test_fast_sweep_of_asian_high_is_sold_with_stop_beyond_wick():
    df = make_day({"12:00": (1.1016, 1.1000, 1.1004)})      # pokes 6 pips above, closes back inside
    t = run(df).trades.iloc[0]
    assert t.Side == "Short" and "asia" in t.Tag
    assert t.EntryTime == pd.Timestamp("2024-01-02 12:05", tz=IST)
    assert t.SL == pytest.approx(1.1016 + SPREAD + 0.0001)      # wick + spread + 1 pip


def test_slow_acceptance_beyond_level_is_not_a_trap():
    ev = {"12:00": (1.1016, 1.1008, 1.1012), "12:05": (1.1016, 1.1011, 1.1013),
          "12:10": (1.1016, 1.1011, 1.1014), "12:15": (1.1015, 1.1000, 1.1004)}
    assert len(run(make_day(ev)).trades) == 0


def test_no_entry_before_trade_start():
    df = make_day({"10:35": (1.1016, 1.1000, 1.1004)})
    assert len(run(df, trade_start="11:00").trades) == 0


def test_long_after_sweep_of_asian_low():
    df = make_day({"13:00": (1.1000, 1.0984, 1.0996)})
    t = run(df).trades.iloc[0]
    assert t.Side == "Long" and t.SL == pytest.approx(1.0984 - 0.0001)
