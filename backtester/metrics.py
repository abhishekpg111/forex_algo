"""Performance statistics for a backtest."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

# How each statistic is displayed: money, pct, ratio, int, pips, duration, date, text
SECTIONS: dict[str, list[tuple[str, str]]] = {
    "Overview": [
        ("Start", "date"), ("End", "date"), ("Duration", "duration"), ("Bars", "int"),
        ("Initial balance", "money"), ("Final balance", "money"),
        ("Net profit", "money"), ("Return %", "pct"), ("CAGR %", "pct"),
        ("Buy & hold return %", "pct"), ("Exposure time %", "pct"),
    ],
    "Risk": [
        ("Max drawdown %", "pct"), ("Max drawdown", "money"),
        ("Longest drawdown", "duration"), ("Sharpe ratio", "ratio"),
        ("Sortino ratio", "ratio"), ("Calmar ratio", "ratio"),
        ("Return / max drawdown", "ratio"),
    ],
    "Trades": [
        ("Total trades", "int"), ("Win rate %", "pct"), ("Profit factor", "ratio"),
        ("Expectancy", "money"), ("Expectancy (R)", "ratio"),
        ("Average win", "money"), ("Average loss", "money"), ("Payoff ratio", "ratio"),
        ("Largest win", "money"), ("Largest loss", "money"),
        ("Total pips", "pips"), ("Average pips per trade", "pips"),
        ("Average trade duration", "duration"),
        ("Long trades", "int"), ("Long win rate %", "pct"),
        ("Short trades", "int"), ("Short win rate %", "pct"),
        ("Max consecutive wins", "int"), ("Max consecutive losses", "int"),
        ("Total commission", "money"), ("Rejected orders", "int"),
    ],
}
FORMATS = {name: kind for rows in SECTIONS.values() for name, kind in rows}


def _streak(mask: np.ndarray) -> int:
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        best = max(best, cur)
    return best


def _safe_div(a: float, b: float) -> float:
    return a / b if b else (math.inf if a > 0 else math.nan)


def drawdown(equity: pd.Series) -> pd.DataFrame:
    peak = equity.cummax()
    dd = equity - peak
    return pd.DataFrame({"Drawdown": dd, "DrawdownPct": dd / peak * 100})


def monthly_returns(equity: pd.Series, initial: float) -> pd.DataFrame:
    """Year x month table of returns in %, plus a compounded 'Year' column."""
    month_end = equity.resample("ME").last().dropna()
    prev = month_end.shift(1)
    prev.iloc[0] = initial
    rets = (month_end / prev - 1) * 100
    table = pd.DataFrame({"year": rets.index.year, "month": rets.index.month, "ret": rets.values})
    pivot = table.pivot(index="year", columns="month", values="ret").reindex(columns=range(1, 13))
    year_end = equity.resample("YE").last().dropna()
    yprev = year_end.shift(1)
    yprev.iloc[0] = initial
    pivot["Year"] = ((year_end / yprev - 1) * 100).values
    return pivot


def compute_stats(equity: pd.Series, trades: pd.DataFrame, data: pd.DataFrame,
                  initial: float, rejected: int = 0) -> dict:
    s: dict = {}
    start, end = equity.index[0], equity.index[-1]
    final = float(equity.iloc[-1])
    s["Start"], s["End"] = start, end
    s["Duration"] = end - start
    s["Bars"] = len(equity)
    s["Initial balance"] = initial
    s["Final balance"] = final
    s["Net profit"] = final - initial
    s["Return %"] = (final / initial - 1) * 100
    years = s["Duration"].total_seconds() / (365.25 * 86400)
    s["CAGR %"] = ((final / initial) ** (1 / years) - 1) * 100 if years >= 30 / 365.25 and final > 0 else math.nan
    s["Buy & hold return %"] = (data["Close"].iloc[-1] / data["Close"].iloc[0] - 1) * 100

    in_market = np.zeros(len(equity), dtype=bool)
    for a, b in zip(trades.get("EntryBar", []), trades.get("ExitBar", [])):
        in_market[int(a):int(b) + 1] = True
    s["Exposure time %"] = in_market.mean() * 100

    dd = drawdown(equity)
    s["Max drawdown %"] = float(dd["DrawdownPct"].min())
    s["Max drawdown"] = float(dd["Drawdown"].min())
    underwater = dd["Drawdown"] < 0
    longest, run_start = pd.Timedelta(0), None
    for t, uw in underwater.items():
        if uw and run_start is None:
            run_start = t
        elif not uw and run_start is not None:
            longest, run_start = max(longest, t - run_start), None
    if run_start is not None:
        longest = max(longest, end - run_start)
    s["Longest drawdown"] = longest

    # daily returns by forex trading day (5pm New York close)
    idx = equity.index if equity.index.tz is not None else equity.index.tz_localize("UTC")
    session = (idx.tz_convert("America/New_York") + pd.Timedelta(hours=7)).normalize()
    daily = pd.concat([pd.Series([initial]), equity.groupby(session.values).last()
                       .reset_index(drop=True)], ignore_index=True)
    rets = daily.pct_change().dropna()
    if len(rets) > 1 and rets.std() > 0:
        s["Sharpe ratio"] = rets.mean() / rets.std() * math.sqrt(252)
        downside = rets[rets < 0]
        dstd = math.sqrt((downside ** 2).sum() / len(rets)) if len(downside) else 0
        s["Sortino ratio"] = rets.mean() / dstd * math.sqrt(252) if dstd else math.nan
    else:
        s["Sharpe ratio"] = s["Sortino ratio"] = math.nan
    mdd = abs(s["Max drawdown %"])
    s["Calmar ratio"] = s["CAGR %"] / mdd if mdd and not math.isnan(s["CAGR %"]) else math.nan
    s["Return / max drawdown"] = s["Return %"] / mdd if mdd else math.nan

    n = len(trades)
    s["Total trades"] = n
    if n:
        pl = trades["PnL"].to_numpy()
        wins, losses = pl[pl > 0], pl[pl <= 0]
        s["Win rate %"] = len(wins) / n * 100
        s["Profit factor"] = _safe_div(wins.sum(), abs(losses.sum()))
        s["Expectancy"] = pl.mean()
        r = trades["R"].to_numpy(dtype=float)
        s["Expectancy (R)"] = float(np.mean(r)) if not np.isnan(r).any() else math.nan
        s["Average win"] = wins.mean() if len(wins) else math.nan
        s["Average loss"] = losses.mean() if len(losses) else math.nan
        s["Payoff ratio"] = (_safe_div(s["Average win"], abs(s["Average loss"]))
                             if len(wins) and len(losses) else math.nan)
        s["Largest win"] = pl.max()
        s["Largest loss"] = pl.min()
        s["Total pips"] = trades["Pips"].sum()
        s["Average pips per trade"] = trades["Pips"].mean()
        s["Average trade duration"] = trades["Duration"].mean()
        longs, shorts = trades[trades["Side"] == "Long"], trades[trades["Side"] == "Short"]
        s["Long trades"] = len(longs)
        s["Long win rate %"] = (longs["PnL"] > 0).mean() * 100 if len(longs) else math.nan
        s["Short trades"] = len(shorts)
        s["Short win rate %"] = (shorts["PnL"] > 0).mean() * 100 if len(shorts) else math.nan
        s["Max consecutive wins"] = _streak(pl > 0)
        s["Max consecutive losses"] = _streak(pl <= 0)
        s["Total commission"] = trades["Commission"].sum()
    else:
        for name, _ in SECTIONS["Trades"]:
            s.setdefault(name, math.nan)
        s["Total trades"] = 0
    s["Rejected orders"] = rejected
    return s


def format_value(value, kind: str, currency: str = "USD") -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    if isinstance(value, float) and math.isinf(value):
        return "∞"
    if kind == "money":
        sign = "-" if value < 0 else ""
        return f"{sign}{abs(value):,.2f} {currency}"
    if kind == "pct":
        return f"{value:,.2f}%"
    if kind == "ratio":
        return f"{value:,.2f}"
    if kind == "int":
        return f"{int(value):,}"
    if kind == "pips":
        return f"{value:,.1f}"
    if kind == "duration":
        td = pd.Timedelta(value)
        days, secs = td.days, td.seconds
        if days >= 1:
            return f"{days}d {secs // 3600}h"
        return f"{secs // 3600}h {(secs % 3600) // 60}m"
    if kind == "date":
        return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M")
    return str(value)
