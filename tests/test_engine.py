"""Engine tests with small hand-made price series and hand-calculated results."""

import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backtester import EMA, RSI, ATR, Backtest, Strategy  # noqa: E402
from backtester.metrics import monthly_returns  # noqa: E402

SPREAD = 0.0002  # 2 pips


def make_data(bars, spread=SPREAD, start="2024-01-01 00:00", freq="1h"):
    """bars: list of (open, high, low, close) bid prices."""
    idx = pd.date_range(start, periods=len(bars), freq=freq, tz="UTC")
    df = pd.DataFrame(bars, columns=["Open", "High", "Low", "Close"], index=idx, dtype=float)
    df["Volume"] = 100.0
    for c in ("Open", "High", "Low", "Close"):
        df["Ask" + c] = df[c] + spread
    return df


def flat(n, price=1.1000):
    return [(price, price + 0.0005, price - 0.0005, price)] * n


class Scripted(Strategy):
    """Places orders on given bars: {bar: (method, kwargs)}."""
    script = {}

    def next(self):
        action = self.script.get(self.i)
        if action:
            method, kw = action
            getattr(self, method)(**kw)


def run(bars, script, **kw):
    cls = type("S", (Scripted,), {"script": script})
    return Backtest(make_data(bars), cls, kw.pop("pair", "EURUSD"), **kw).run()


def test_long_fills_at_next_ask_open_and_closes_at_bid():
    bars = flat(3) + [(1.1010, 1.1015, 1.1005, 1.1010)] * 3
    r = run(bars, {1: ("buy", dict(units=10_000)), 3: ("close", {})})
    t = r.trades.iloc[0]
    assert t.EntryPrice == pytest.approx(1.1000 + SPREAD)       # bar 2 ask open
    assert t.ExitPrice == pytest.approx(1.1010)                 # bar 4 bid open
    assert t.PnL == pytest.approx(10_000 * (1.1010 - 1.1002))   # 8 USD
    assert t.Pips == pytest.approx(8.0)
    assert r.stats["Final balance"] == pytest.approx(10_008)


def test_short_pays_spread_on_exit():
    bars = flat(6)
    r = run(bars, {1: ("sell", dict(units=10_000)), 3: ("close", {})})
    t = r.trades.iloc[0]
    assert t.EntryPrice == pytest.approx(1.1000)                # bid open
    assert t.ExitPrice == pytest.approx(1.1002)                 # ask open
    assert t.PnL == pytest.approx(-2.0)                          # just the spread


def test_stop_loss_hit_inside_bar():
    bars = flat(3) + [(1.1000, 1.1005, 1.0960, 1.0970)] + flat(2, 1.0970)
    r = run(bars, {1: ("buy", dict(units=10_000, sl=1.0980))})
    t = r.trades.iloc[0]
    assert t.ExitReason == "Stop loss"
    assert t.ExitPrice == pytest.approx(1.0980)
    assert t.PnL == pytest.approx(10_000 * (1.0980 - 1.1002))


def test_gap_through_stop_fills_at_open():
    bars = flat(3) + [(1.0950, 1.0955, 1.0940, 1.0945)] + flat(2, 1.0945)
    r = run(bars, {1: ("buy", dict(units=10_000, sl=1.0980))})
    assert r.trades.iloc[0].ExitPrice == pytest.approx(1.0950)


def test_take_profit_and_both_in_one_bar_assumes_stop_first():
    bars = flat(3) + [(1.1000, 1.1100, 1.0900, 1.1000)] + flat(2)
    r = run(bars, {1: ("buy", dict(units=10_000, sl_pips=20, tp_pips=20))})
    assert r.trades.iloc[0].ExitReason == "Stop loss"
    bars = flat(3) + [(1.1000, 1.1100, 1.0995, 1.1050)] + flat(2)
    r = run(bars, {1: ("buy", dict(units=10_000, sl_pips=20, tp_pips=20))})
    t = r.trades.iloc[0]
    assert t.ExitReason == "Take profit"
    assert t.ExitPrice == pytest.approx(1.1002 + 0.0020)
    assert t.R == pytest.approx(1.0)


def test_short_stop_uses_ask_prices():
    # bid high 1.1015 < stop 1.1020, but ask high 1.1017... still below; then ask high 1.1021 hits
    bars = flat(3) + [(1.1000, 1.1015, 1.0995, 1.1010), (1.1010, 1.1019, 1.1005, 1.1010)] + flat(2)
    r = run(bars, {1: ("sell", dict(units=10_000, sl=1.1020))})
    t = r.trades.iloc[0]
    assert t.ExitReason == "Stop loss" and t.ExitBar == 4      # ask high 1.1021 >= 1.1020
    assert t.ExitPrice == pytest.approx(1.1020)


def test_risk_sizing_loses_about_the_risk_at_stop():
    bars = flat(3) + [(1.1000, 1.1005, 1.0900, 1.0950)] + flat(2, 1.0950)
    r = run(bars, {1: ("buy", dict(risk=0.01, sl_pips=30))}, lot_step=1)
    t = r.trades.iloc[0]
    assert t.PnL == pytest.approx(-100, abs=0.5)                 # 1% of 10,000
    assert t.R == pytest.approx(-1.0)


def test_usdjpy_profit_converted_to_usd():
    bars = [(150.00, 150.05, 149.95, 150.00)] * 3 + [(151.00, 151.05, 150.95, 151.00)] * 3
    cls = type("S", (Scripted,), {"script": {1: ("buy", dict(units=10_000)), 3: ("close", {})}})
    r = Backtest(make_data(bars, spread=0.02), cls, "USDJPY").run()
    t = r.trades.iloc[0]
    jpy = 10_000 * (151.00 - 150.02)
    assert t.PnL == pytest.approx(jpy / 151.00)                  # converted at exit rate
    assert t.Pips == pytest.approx(98.0)


def test_cross_pair_uses_conversion_array():
    bars = flat(3) + [(1.1010, 1.1015, 1.1005, 1.1010)] * 3
    cls = type("S", (Scripted,), {"script": {1: ("buy", dict(units=10_000)), 3: ("close", {})}})
    conv = np.full(len(bars), 1.25)                              # e.g. GBPUSD for EURGBP
    r = Backtest(make_data(bars), cls, "EURGBP", conversion=conv).run()
    assert r.trades.iloc[0].PnL == pytest.approx(8 * 1.25)


def test_commission_both_sides():
    bars = flat(6)
    r = run(bars, {1: ("buy", dict(lots=1)), 3: ("close", {})}, commission_per_lot=3.5)
    t = r.trades.iloc[0]
    assert t.Commission == pytest.approx(7.0)
    assert t.PnL == pytest.approx(-100_000 * SPREAD - 7.0)


def test_opposite_order_reverses_without_hedging():
    bars = flat(8)
    r = run(bars, {1: ("buy", dict(units=10_000)), 3: ("sell", dict(units=10_000))})
    assert list(r.trades.Side) == ["Long", "Short"]
    assert r.trades.iloc[0].ExitReason == "Reversed"
    assert r.trades.iloc[1].ExitReason == "End of data"


def test_margin_and_invalid_stop_rejections():
    bars = flat(5)
    r = run(bars, {1: ("buy", dict(lots=100))}, leverage=30)    # needs ~366k margin
    assert r.trades.empty and r.rejected.iloc[0].reason == "not enough margin"
    r = run(bars, {1: ("buy", dict(units=1000, sl=1.2000))})
    assert r.trades.empty and "wrong side" in r.rejected.iloc[0].reason


def test_trailing_stop_moves_and_exits():
    bars = (flat(3) + [(1.1000, 1.1050, 1.0995, 1.1045), (1.1045, 1.1048, 1.1020, 1.1025)] + flat(2, 1.1025))
    r = run(bars, {1: ("buy", dict(units=10_000, trail_pips=20))})
    t = r.trades.iloc[0]
    assert t.ExitReason == "Trailing stop"
    assert t.ExitPrice == pytest.approx(1.1050 - 0.0020)       # high of bar 3 minus 20 pips


def test_strategy_never_sees_future_bars():
    seen = []

    class Peek(Strategy):
        def init(self):
            self.full_len = len(self.data.Close)                # full data during init

        def next(self):
            seen.append((self.i, len(self.data.Close), self.data.Close[-1], self.data.time))

    df = make_data([(1 + k / 1000,) * 4 for k in range(10)])
    Backtest(df, Peek, "EURUSD").run()
    for i, n, last, t in seen:
        assert n == i + 1 and last == pytest.approx(1 + i / 1000) and t == df.index[i]


def test_equity_curve_and_stats_consistency():
    bars = flat(3) + [(1.1010, 1.1015, 1.1005, 1.1010)] * 3 + flat(3, 1.0990)
    r = run(bars, {1: ("buy", dict(units=10_000)), 3: ("close", {}),
                   5: ("buy", dict(units=10_000)), 6: ("close", {})})
    assert r.stats["Total trades"] == 2
    assert r.stats["Net profit"] == pytest.approx(r.trades.PnL.sum())
    assert r.equity.Equity.iloc[-1] == pytest.approx(10_000 + r.trades.PnL.sum())
    assert r.stats["Win rate %"] == pytest.approx(50)
    wins, losses = r.trades.PnL[r.trades.PnL > 0].sum(), r.trades.PnL[r.trades.PnL <= 0].sum()
    assert r.stats["Profit factor"] == pytest.approx(wins / -losses)


def test_monthly_returns_compound():
    idx = pd.date_range("2024-01-31", periods=3, freq="ME", tz="UTC")
    eq = pd.Series([11_000, 9_900, 9_900], index=idx)
    m = monthly_returns(eq, 10_000)
    assert m.loc[2024, 1] == pytest.approx(10.0)
    assert m.loc[2024, 2] == pytest.approx(-10.0)
    assert m.loc[2024, "Year"] == pytest.approx(-1.0)


def test_indicators_match_reference_values():
    close = np.array([44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08,
                      45.89, 46.03, 45.61, 46.28, 46.28, 46.00, 46.03, 46.41, 46.22, 45.64])
    rsi = RSI(close, 14)
    assert rsi[14] == pytest.approx(70.46, abs=0.05)             # classic Wilder example
    ema = EMA(close, 10)
    assert ema[9] == pytest.approx(close[:10].mean())
    atr = ATR(close + 0.5, close - 0.5, close, 5)
    assert not math.isnan(atr[4]) and math.isnan(atr[3])


def test_report_builds(tmp_path):
    from strategies import MACross
    rng = np.random.default_rng(0)
    c = 1.10 + np.cumsum(rng.normal(0, 0.0008, 600))
    o = np.r_[c[0], c[:-1]]
    bars = list(zip(o, np.maximum(o, c) + 0.0003, np.minimum(o, c) - 0.0003, c))
    r = Backtest(make_data(bars), MACross, "EURUSD", interval="1h").run({"fast": 10, "slow": 30})
    path = r.save_report(str(tmp_path / "r.html"))
    text = open(path, encoding="utf-8").read()
    assert "MACross" in text and "LightweightCharts" in text and r.stats["Total trades"] > 0


def test_limit_orders_fill_at_limit_price_and_skip_target_on_fill_bar():
    # sell limit at 1.1020: bar 3 trades up to 1.1025 -> filled at 1.1020 (bid)
    bars = flat(3) + [(1.1000, 1.1025, 1.0995, 1.1010)] + [(1.1010, 1.1012, 1.0985, 1.0990)] + flat(2, 1.0990)
    r = run(bars, {1: ("sell", dict(units=10_000, limit=1.1020, sl=1.1030, tp=1.0990))})
    t = r.trades.iloc[0]
    assert t.EntryPrice == pytest.approx(1.1020) and t.EntryBar == 3
    # bar 3's low (ask 1.0997) did not reach 1.0990; bar 4's ask low 1.0987 did
    assert t.ExitReason == "Take profit" and t.ExitBar == 4


def test_limit_gap_fills_at_open_and_cancel():
    bars = flat(3) + [(1.1030, 1.1035, 1.1028, 1.1030)] + flat(2, 1.1030)
    r = run(bars, {1: ("sell", dict(units=10_000, limit=1.1020, sl=1.1050))})
    assert r.trades.iloc[0].EntryPrice == pytest.approx(1.1030)     # better than the limit

    class LimitThenCancel(Strategy):
        def next(self):
            if self.i == 1:
                self.buy(units=10_000, limit=1.0900)
            if self.i == 2:
                self.cancel_orders()
    bars = flat(3) + [(1.0890, 1.0895, 1.0880, 1.0890)] + flat(2)
    assert Backtest(make_data(bars), LimitThenCancel, "EURUSD").run().trades.empty


def test_limit_on_wrong_side_of_market_is_rejected():
    bars = flat(6)
    r = run(bars, {1: ("buy", dict(units=10_000, limit=1.1010))})   # above the market
    assert r.trades.empty and "above the market" in r.rejected.iloc[0].reason
