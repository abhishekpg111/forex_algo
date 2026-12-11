"""SessionBoxBias on hand-made 5-minute days (times below are IST)."""

import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backtester import Backtest  # noqa: E402
from strategies.session_box_bias import SessionBoxBias  # noqa: E402

IST = "Asia/Kolkata"
SPREAD = 0.0001


def make_day(box1, box2, events=(), base=None):
    """
    5-minute bars for 2024-01-02 05:30 IST to 2024-01-03 04:00 IST.
    box1 / box2: (low, high) reached inside each window; elsewhere price sits at `base`.
    events: list of ("HH:MM" IST, close) – that bar closes at `close` (and its range covers it).
    """
    idx = pd.date_range("2024-01-02 05:30", "2024-01-03 04:00", freq="5min", tz=IST).tz_convert("UTC")
    base = base if base is not None else (box2[0] + box2[1]) / 2
    ev = {pd.Timestamp(f"2024-01-02 {t}", tz=IST) if t >= "05:30" else pd.Timestamp(f"2024-01-03 {t}", tz=IST): c
          for t, c in events}
    rows, price = [], base
    for t in idx:
        local = t.tz_convert(IST)
        hm = local.strftime("%H:%M")
        o = price
        if local.date() == pd.Timestamp("2024-01-02").date() and "06:30" <= hm < "10:30":
            lo, hi = box1
            c = (box2[0] + box2[1]) / 2
            h, l = (hi, lo) if hm == "08:00" else (max(o, c), min(o, c))
        elif local.date() == pd.Timestamp("2024-01-02").date() and "10:30" <= hm < "11:30":
            lo, hi = box2
            c = (lo + hi) / 2
            h, l = (hi, lo) if hm == "11:00" else (max(o, c), min(o, c))
        else:
            c = ev.get(local, price)
            h, l = max(o, c), min(o, c)
        rows.append((o, h, l, c))
        price = c
    df = pd.DataFrame(rows, index=idx, columns=["Open", "High", "Low", "Close"])
    df["Volume"] = 1.0
    for col in ("Open", "High", "Low", "Close"):
        df["Ask" + col] = df[col] + SPREAD
    return df


def run(df, **params):
    return Backtest(df, SessionBoxBias, "EURUSD", interval="5m").run(params)


def test_bullish_box2_low_in_box1_buys_top_break_with_1_to_3():
    # Box 1 1.1000-1.1100; Box 2 1.1010-1.1030 sits low -> top gap 70p > bottom gap 10p
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("12:00", 1.1035)])
    r = run(df)
    assert len(r.trades) == 1
    t = r.trades.iloc[0]
    assert t.Side == "Long" and t.Tag == "Bullish"
    assert t.EntryTime == pd.Timestamp("2024-01-02 12:05", tz=IST)   # next candle's open
    assert t.EntryPrice == pytest.approx(1.1035 + SPREAD)              # ask
    assert t.SL == pytest.approx(1.1010)                                # Box 2 bottom
    assert t.TP == pytest.approx(t.EntryPrice + 3 * (t.EntryPrice - 1.1010))
    # never hits stop or target -> closed by the 02:30 time exit
    assert t.ExitReason == "Time exit"
    assert t.ExitTime == pd.Timestamp("2024-01-03 02:30", tz=IST)


def test_bearish_box2_high_in_box1_sells_bottom_break():
    df = make_day((1.1000, 1.1100), (1.1070, 1.1090), events=[("13:00", 1.1065)])
    t = run(df).trades.iloc[0]
    assert t.Side == "Short" and t.SL == pytest.approx(1.1090)
    assert t.EntryPrice == pytest.approx(1.1065)                         # bid
    assert t.TP == pytest.approx(1.1065 - 3 * (1.1090 - 1.1065))


def test_box2_in_the_middle_means_no_trade():
    df = make_day((1.1000, 1.1100), (1.1040, 1.1060), events=[("12:00", 1.1070)])
    r = run(df)
    assert r.trades.empty
    assert any("No trade" in (b.label or "") for b in r.boxes)


def test_break_after_cutoff_is_ignored():
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("16:00", 1.1040)])  # closes 16:05
    assert run(df).trades.empty
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("15:55", 1.1040)])  # closes 16:00
    assert len(run(df).trades) == 1


def test_wrong_side_break_is_ignored_then_trade_on_our_side():
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030),
                  events=[("12:00", 1.1005), ("12:30", 1.1020), ("13:00", 1.1040)])
    t = run(df).trades.iloc[0]
    assert t.Side == "Long" and t.EntryTime == pd.Timestamp("2024-01-02 13:05", tz=IST)


def test_box2_completely_below_box1_is_bullish():
    df = make_day((1.1000, 1.1100), (1.0950, 1.0980), events=[("12:00", 1.0990)])
    t = run(df).trades.iloc[0]
    assert t.Side == "Long" and t.SL == pytest.approx(1.0950)


def test_target_hit_and_one_trade_per_day():
    entry = 1.1035 + SPREAD
    tp = entry + 3 * (entry - 1.1010)
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030),
                  events=[("12:00", 1.1035), ("13:00", tp + 0.0005), ("14:00", 1.1020), ("15:00", 1.1050)])
    r = run(df)
    assert len(r.trades) == 1
    t = r.trades.iloc[0]
    assert t.ExitReason == "Take profit" and t.R == pytest.approx(3.0)


def test_risk_is_one_percent_at_stop():
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("12:00", 1.1035), ("13:00", 1.1000)])
    t = run(df).trades.iloc[0]
    assert t.ExitReason == "Stop loss"
    assert t.PnL == pytest.approx(-100, abs=3)   # 1% of 10,000 (lot rounding)


def test_fixed_stop_in_pips():
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("12:00", 1.1035)])
    t = run(df, sl_pips=5).trades.iloc[0]
    assert t.SL == pytest.approx(t.EntryPrice - 0.0005)
    assert t.TP == pytest.approx(t.EntryPrice + 0.0015)


def test_limit_entry_5_pips_from_box2_stop_after_break():
    # bearish: Box 2 1.1070-1.1090 high in Box 1; break below at 12:00, pullback to 1.1085 at 13:00
    df = make_day((1.1000, 1.1100), (1.1070, 1.1090), events=[("12:00", 1.1065), ("13:00", 1.1086), ("14:00", 1.1060)])
    t = run(df, entry_from_sl_pips=5).trades.iloc[0]
    assert t.Side == "Short" and t.EntryPrice == pytest.approx(1.1085)   # 5 pips under the 1.1090 stop
    assert t.SL == pytest.approx(1.1090) and t.TP == pytest.approx(1.1085 - 0.0015)
    assert t.EntryTime == pd.Timestamp("2024-01-02 13:00", tz=IST)


def test_limit_entry_without_waiting_and_expiry():
    # no break needed: price rises back to 1.1086 at 12:00 -> filled
    df = make_day((1.1000, 1.1100), (1.1070, 1.1090), events=[("12:00", 1.1086), ("13:00", 1.1060)])
    assert len(run(df, entry_from_sl_pips=5, wait_for_break=False).trades) == 1
    # waiting for a break: there is none, so no trade
    assert run(df, entry_from_sl_pips=5).trades.empty
    # pullback only after the 16:00 cut-off -> expired
    df = make_day((1.1000, 1.1100), (1.1070, 1.1090), events=[("12:00", 1.1065), ("16:30", 1.1086)])
    assert run(df, entry_from_sl_pips=5).trades.empty


def test_per_pair_entry_points():
    df = make_day((1.1000, 1.1100), (1.1070, 1.1090), events=[("12:00", 1.1065), ("13:00", 1.1086), ("14:00", 1.1060)])
    t = run(df, entry_points="AUDUSD=50,EURUSD=40").trades.iloc[0]   # 40 points = 4 pips
    assert t.EntryPrice == pytest.approx(1.1090 - 0.0004)
    # pair not listed -> breakout entry (entry_from_sl_pips = 0)
    t = run(df, entry_points="AUDUSD=50").trades.iloc[0]
    assert t.EntryTime == pd.Timestamp("2024-01-02 12:05", tz=IST)


def test_breakout_needs_5_consecutive_closes():
    # closes above Box 2 top (1.1030) at 12:00-12:15, back inside at 12:20, then 12:25-12:45 above
    ev = [(f"12:{m:02d}", 1.1035) for m in (0, 5, 10, 15)] + [("12:20", 1.1025)] + \
         [(f"12:{m:02d}", 1.1036) for m in (25, 30, 35, 40, 45)] + [("12:50", 1.1036), ("12:55", 1.1025)]
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=ev)
    t = run(df, confirm_candles=5).trades.iloc[0]
    assert t.EntryTime == pd.Timestamp("2024-01-02 12:50", tz=IST)   # after the 12:45 candle, the 5th in a row
    assert len(run(df, confirm_candles=6).trades) == 1                 # 12:50 is the 6th
    assert run(df, confirm_candles=7).trades.empty


def _to_summer(df):
    """Move a 2 Jan day to 2 Jul (UK summer time) and one hour earlier in IST."""
    df = df.copy()
    df.index = df.index + pd.Timedelta(days=182) - pd.Timedelta(hours=1)
    return df


def test_summer_time_moves_all_times_one_hour_earlier_in_ist():
    df = _to_summer(make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("12:00", 1.1035)]))
    r = run(df)
    assert len(r.trades) == 1
    t = r.trades.iloc[0]
    assert t.Side == "Long" and t.SL == pytest.approx(1.1010)
    assert t.EntryTime == pd.Timestamp("2024-07-02 11:05", tz=IST)
    assert t.ExitTime == pd.Timestamp("2024-07-03 01:30", tz=IST)
    box1, box2 = r.boxes[0], r.boxes[1]
    assert box1.start == pd.Timestamp("2024-07-02 05:30", tz=IST)
    assert box2.end == pd.Timestamp("2024-07-02 10:30", tz=IST)


def test_dst_zone_off_keeps_fixed_ist_times():
    df = _to_summer(make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("12:00", 1.1035)]))
    r = run(df, dst_zone="")
    # boxes read at the winter IST times, which no longer match the data -> different trade or none
    assert not len(r.trades) or r.trades.iloc[0].EntryTime != pd.Timestamp("2024-07-02 11:05", tz=IST)


def test_times_for_summer_moves_winter_one_hour_later():
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=[("12:00", 1.1035)])
    df.index = df.index + pd.Timedelta(hours=1)          # same day, winter, one hour later in IST
    r = run(df, times_for="summer")
    t = r.trades.iloc[0]
    assert t.EntryTime == pd.Timestamp("2024-01-02 13:05", tz=IST)
    assert t.ExitTime == pd.Timestamp("2024-01-03 03:30", tz=IST)
    assert r.boxes[0].start == pd.Timestamp("2024-01-02 07:30", tz=IST)


def test_no_trade_without_1_to_1_room_to_box1_far_side():
    # Box 2 completely below Box 1 -> bullish. Break close 1.1060: risk 120p to 1.0940,
    # room to Box 1 top only 40p -> skipped
    df = make_day((1.1000, 1.1100), (1.0940, 1.0990), events=[("12:00", 1.1060)])
    assert len(run(df).trades) == 0
    assert len(run(df, min_room_rr=0).trades) == 1
    # a break close of 1.0995 has 105p of room for 55p of risk -> trades
    df = make_day((1.1000, 1.1100), (1.0940, 1.0990), events=[("12:00", 1.0995)])
    assert len(run(df).trades) == 1


def test_no_trade_if_box1_far_side_hit_before_entry():
    # bullish; price spikes to Box 1 top at 11:45, then the break comes later
    events = [("11:45", 1.1101), ("11:50", 1.1020), ("12:30", 1.1035)]
    df = make_day((1.1000, 1.1100), (1.1010, 1.1030), events=events)
    assert len(run(df).trades) == 0
    t = run(df, skip_if_box1_hit=False, min_room_rr=0).trades.iloc[0]
    assert t.EntryTime == pd.Timestamp("2024-01-02 11:50", tz=IST)
