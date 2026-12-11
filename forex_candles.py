"""
Fetch forex OHLCV candles from Dukascopy (free historical data, about 2003
onward for major pairs) for backtesting, and optionally render a
TradingView-style candlestick chart (light mode by default) as a PNG.

Requirements:
    pip install dukascopy-python pandas matplotlib

Usage (Python):
    from forex_candles import get_forex_candles

    # Last month of 1h bid candles
    df = get_forex_candles("EURUSD", interval="1h", period="1mo")

    # An explicit backtest range, cached to disk so re-runs are instant
    df = get_forex_candles("GBPJPY", "15m", start="2022-01-01", end="2024-01-01",
                           cache_dir="data")

    # Candles plus a chart image (PNG bytes, also saved to a file)
    df, png = get_forex_candles("USDJPY", "4h", "6mo", return_chart=True,
                                save_path="usdjpy.png")

Usage (CLI):
    python forex_candles.py EURUSD -i 1h -p 1mo --chart eurusd.png
    python forex_candles.py GBPUSD -i 5m --start 2023-01-01 --end 2023-06-30 --csv gbpusd.csv
"""

from __future__ import annotations

import argparse
import io
import os
from typing import Optional, Tuple, Union

import matplotlib

matplotlib.use("Agg")  # headless rendering
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
from matplotlib.collections import LineCollection, PolyCollection

# --------------------------------------------------------------------------- #
# Inputs / validation
# --------------------------------------------------------------------------- #

# Timeframes Dukascopy serves directly: label -> (interval, TimeUnit name)
NATIVE_INTERVALS = {
    "1m": (1, "MINUTE"), "5m": (5, "MINUTE"), "10m": (10, "MINUTE"),
    "15m": (15, "MINUTE"), "30m": (30, "MINUTE"), "1h": (1, "HOUR"),
    "4h": (4, "HOUR"), "1d": (1, "DAY"), "1wk": (1, "WEEK"), "1mo": (1, "MONTH"),
}
# Extra timeframes built by combining smaller native candles: label -> (base, pandas rule)
RESAMPLED_INTERVALS = {
    "2m": ("1m", "2min"), "3m": ("1m", "3min"), "45m": ("15m", "45min"),
    "2h": ("1h", "2h"), "3h": ("1h", "3h"), "6h": ("1h", "6h"), "12h": ("1h", "12h"),
}
ALIASES = {"60m": "1h", "1w": "1wk", "1M": "1mo", "d": "1d", "1D": "1d", "1W": "1wk"}

PERIODS = {"1d": pd.DateOffset(days=1), "5d": pd.DateOffset(days=5),
           "1wk": pd.DateOffset(weeks=1), "1mo": pd.DateOffset(months=1),
           "3mo": pd.DateOffset(months=3), "6mo": pd.DateOffset(months=6),
           "1y": pd.DateOffset(years=1), "2y": pd.DateOffset(years=2),
           "5y": pd.DateOffset(years=5), "10y": pd.DateOffset(years=10),
           "20y": pd.DateOffset(years=20)}


def to_dukascopy_symbol(pair: str) -> str:
    """'EURUSD', 'EUR/USD', 'eur-usd' or 'EURUSD=X' -> 'EUR-USD'."""
    p = pair.upper().replace("=X", "")
    for ch in "/-_ ":
        p = p.replace(ch, "")
    if len(p) != 6:
        raise ValueError(f"Expected a 6-letter forex pair like EURUSD, got '{pair}'")
    return f"{p[:3]}-{p[3:]}"


def _resolve_range(period, start, end):
    """Turn period / start / end inputs into a UTC (start, end) pair."""
    end_ts = pd.Timestamp(end) if end is not None else pd.Timestamp.now(tz="UTC")
    end_ts = end_ts.tz_localize("UTC") if end_ts.tzinfo is None else end_ts.tz_convert("UTC")
    if start is not None:
        start_ts = pd.Timestamp(start)
        start_ts = start_ts.tz_localize("UTC") if start_ts.tzinfo is None else start_ts.tz_convert("UTC")
    elif period == "ytd":
        start_ts = pd.Timestamp(year=end_ts.year, month=1, day=1, tz="UTC")
    elif period in PERIODS:
        start_ts = end_ts - PERIODS[period]
    else:
        raise ValueError(f"Unsupported period '{period}'. Use one of: "
                         f"{sorted(PERIODS) + ['ytd']}, or pass start/end dates.")
    if start_ts >= end_ts:
        raise ValueError("start must be earlier than end")
    return start_ts.to_pydatetime(), end_ts.to_pydatetime()


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #

def _download(symbol, interval, side, start, end) -> pd.DataFrame:
    import dukascopy_python as dk

    n, unit = NATIVE_INTERVALS[interval]
    candles = dk.fetch_candles(symbol, n, dk.TimeUnit[unit], dk.OfferSide[side],
                               start, end)
    df = dk.to_dataframe(candles)
    if df.empty:
        return df
    df = df.rename(columns=str.capitalize)[["Open", "High", "Low", "Close", "Volume"]]
    return df[~df.index.duplicated(keep="last")].sort_index()


OHLC_AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum",
            "AskOpen": "first", "AskHigh": "max", "AskLow": "min", "AskClose": "last"}


def _aggregate(df: pd.DataFrame, keys) -> pd.DataFrame:
    """Combine candles into bigger ones; `keys` is a resample rule or a grouping array."""
    agg = {k: v for k, v in OHLC_AGG.items() if k in df.columns}
    if isinstance(keys, str):
        out = df.resample(keys, origin="start_day").agg(agg)
    else:
        out = df.groupby(keys).agg(agg)
    return out.dropna(subset=["Open"])


def _ny_daily(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build daily candles that close at 5pm New York (the forex market's daily close,
    as used by brokers and TradingView). Each candle is labelled with its trading
    date at 00:00 UTC, e.g. Monday's candle runs Sunday 17:00 to Monday 17:00 NY.
    There are no Sunday candles.
    """
    ny = df.index.tz_convert("America/New_York")
    session = (ny + pd.Timedelta(hours=7)).normalize().tz_localize(None)
    out = _aggregate(df, session)
    out.index = pd.DatetimeIndex(out.index).tz_localize("UTC")
    return out[out.index.dayofweek < 5]


def fetch_candles(pair: str, interval: str = "1h", period: Optional[str] = "1mo",
                  start=None, end=None, price: str = "bid", day_close: str = "ny",
                  cache_dir: Optional[str] = None) -> pd.DataFrame:
    """
    Download OHLCV candles for a forex pair from Dukascopy.

    price      "bid" (what TradingView and most brokers chart), "ask", "mid", or
               "both": bid Open/High/Low/Close/Volume plus AskOpen/AskHigh/AskLow/AskClose
               (what the backtester uses for realistic fills).
    day_close  for interval "1d": "ny" (default) closes each day at 5pm New York like
               brokers and TradingView, built from hourly data; "utc" uses midnight UTC.
    Times are UTC. Volume is Dukascopy's tick volume.
    """
    interval = ALIASES.get(interval, interval)
    if interval not in NATIVE_INTERVALS and interval not in RESAMPLED_INTERVALS:
        raise ValueError(f"Unsupported interval '{interval}'. Use one of: "
                         f"{list(NATIVE_INTERVALS) + list(RESAMPLED_INTERVALS)}")
    price = price.lower()
    if price not in ("bid", "ask", "mid", "both"):
        raise ValueError("price must be 'bid', 'ask', 'mid' or 'both'")
    if day_close not in ("ny", "utc"):
        raise ValueError("day_close must be 'ny' or 'utc'")

    symbol = to_dukascopy_symbol(pair)
    start_dt, end_dt = _resolve_range(period, start, end)
    ny_daily = interval == "1d" and day_close == "ny"
    if ny_daily:
        base_interval, rule = "1h", None
        # include the Sunday-evening open that belongs to the first trading day
        start_dt = start_dt - pd.Timedelta(hours=7)
    else:
        base_interval, rule = RESAMPLED_INTERVALS.get(interval, (interval, None))

    attrs = dict(pair=symbol.replace("-", ""), interval=interval, price=price,
                 day_close=day_close if interval == "1d" else None)
    cache_file = None
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        tag = f"_{day_close}" if interval == "1d" else ""
        cache_file = os.path.join(
            cache_dir, f"{symbol}_{interval}{tag}_{price}_{start_dt:%Y%m%d%H%M}_{end_dt:%Y%m%d%H%M}.csv")
        if os.path.exists(cache_file):
            df = pd.read_csv(cache_file, index_col=0)
            df.index = pd.to_datetime(df.index, utc=True)
            df.index.name = "Datetime"
            df.attrs.update(attrs)
            return df

    if price in ("mid", "both"):
        bid = _download(symbol, base_interval, "BID", start_dt, end_dt)
        ask = _download(symbol, base_interval, "ASK", start_dt, end_dt)
        bid, ask = bid.align(ask, join="inner")
        cols = ["Open", "High", "Low", "Close"]
        if price == "mid":
            df = (bid[cols] + ask[cols]) / 2
            df["Volume"] = bid["Volume"]
        else:
            df = bid.copy()
            for c in cols:
                df["Ask" + c] = ask[c]
    else:
        df = _download(symbol, base_interval, price.upper(), start_dt, end_dt)

    if df.empty:
        raise RuntimeError(f"No data returned for {symbol} ({interval}, "
                           f"{start_dt:%Y-%m-%d} to {end_dt:%Y-%m-%d}).")

    # Drop flat zero-volume candles (weekend / market-closed filler)
    flat = (df["Volume"] == 0) & (df["High"] == df["Low"])
    df = df[~flat]

    if ny_daily:
        df = _ny_daily(df)
        # drop a partial first session that only exists because of the 7h look-back
        df = df[df.index >= pd.Timestamp(start_dt + pd.Timedelta(hours=7)).normalize()]
    elif rule:
        df = _aggregate(df, rule)

    df.index.name = "Datetime"
    if cache_file:
        df.to_csv(cache_file)
    df.attrs.update(attrs)
    return df


# --------------------------------------------------------------------------- #
# TradingView-style chart
# --------------------------------------------------------------------------- #

THEMES = {
    "dark": dict(bg="#131722", grid="#1E222D", text="#B2B5BE", border="#2A2E39",
                 title="#D1D4DC", crosshair="#758696"),
    "light": dict(bg="#FFFFFF", grid="#F0F3FA", text="#131722", border="#E0E3EB",
                  title="#131722", crosshair="#9598A1"),
}
UP_COLOR = "#089981"     # TradingView default bull colour
DOWN_COLOR = "#F23645"   # TradingView default bear colour

UP_VOL_COLOR = (8 / 255, 153 / 255, 129 / 255, 0.5)    # volume bars, 50% opacity
DOWN_VOL_COLOR = (242 / 255, 54 / 255, 69 / 255, 0.5)

TV_INTERVAL_LABEL = {"1m": "1", "2m": "2", "3m": "3", "5m": "5", "10m": "10",
                     "15m": "15", "30m": "30", "45m": "45", "1h": "1h", "2h": "2h",
                     "3h": "3h", "4h": "4h", "6h": "6h", "12h": "12h", "1d": "1D",
                     "1wk": "1W", "1mo": "1M"}


def _fmt_volume(v: float) -> str:
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= div:
            return f"{v / div:.2f}{suf}"
    return f"{v:.2f}"


def _price_decimals(df: pd.DataFrame) -> int:
    # JPY pairs quote to 3 decimals, most others to 5 (TradingView's FX precision)
    return 3 if df["Close"].iloc[-1] > 20 else 5


def _time_labels(idx: pd.DatetimeIndex, interval: str, target: int = 11):
    """TradingView-like time axis: ticks on round times, dates when the day changes."""
    if len(idx) == 0:
        return [], []
    idx = idx.as_unit("ns")  # newer pandas may store us/s resolution
    ns = idx.asi8
    day = idx.normalize()
    candidates = []  # (bucket keys, label function), finest first
    for m in (5, 10, 15, 30, 60, 120, 180, 240, 360, 720):
        candidates.append((ns // (m * 60_000_000_000), "time"))
    candidates.append((day.asi8, "day"))
    candidates.append(((idx - pd.to_timedelta(idx.dayofweek, unit="D")).normalize().asi8, "day"))
    candidates.append((idx.year * 12 + idx.month, "month"))
    candidates.append((idx.year * 12 + (idx.month - 1) // 3, "month"))
    for yrs in (1, 2, 5, 10):
        candidates.append((idx.year // yrs, "year"))

    for keys, kind in candidates:
        starts = [0] + [i for i in range(1, len(idx)) if keys[i] != keys[i - 1]]
        if len(starts) <= target:
            break
    positions, labels, prev = [], [], None
    for p in starts:
        t = idx[p]
        if kind == "time":
            lbl = t.strftime("%d %b") if prev is None or t.date() != prev.date() else t.strftime("%H:%M")
        elif kind == "day":
            lbl = t.strftime("%b") if prev is None or t.month != prev.month else str(t.day)
            if prev is None or t.year != prev.year:
                lbl = t.strftime("%b '%y")
        elif kind == "month":
            lbl = str(t.year) if prev is None or t.year != prev.year else t.strftime("%b")
        else:
            lbl = str(t.year)
        positions.append(p)
        labels.append(lbl)
        prev = t
    # drop a first label that sits too close to the second one
    if len(positions) > 1 and positions[1] - positions[0] < len(idx) / (target * 2.5):
        positions, labels = positions[1:], labels[1:]
    return positions, labels


def plot_tradingview(df: pd.DataFrame, theme: str = "light", width: int = 1600,
                     height: int = 900, dpi: int = 100, max_candles: Optional[int] = 200,
                     show_volume: bool = True,
                     save_path: Optional[str] = None) -> bytes:
    """Render a TradingView-look candlestick chart. Returns PNG bytes."""
    c = THEMES[theme]
    data = df.tail(max_candles) if max_candles else df
    n = len(data)
    o, h, l, cl = (data[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    up = cl >= o
    colors = [UP_COLOR if u else DOWN_COLOR for u in up]
    dec = _price_decimals(data)

    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi, facecolor=c["bg"])
    ax = fig.add_axes([0.025, 0.05, 0.905, 0.89], facecolor=c["bg"])

    # --- candles (no gaps for weekends, like TradingView) ---
    body_w = 0.7
    wicks = LineCollection([((i, l[i]), (i, h[i])) for i in range(n)],
                           colors=colors, linewidths=1, zorder=2)
    bodies = []
    min_body = (h.max() - l.min()) * 0.0008  # doji still visible
    for i in range(n):
        lo, hi = sorted((o[i], cl[i]))
        if hi - lo < min_body:
            hi = lo + min_body
        x0, x1 = i - body_w / 2, i + body_w / 2
        bodies.append([(x0, lo), (x0, hi), (x1, hi), (x1, lo)])
    ax.add_collection(wicks)
    ax.add_collection(PolyCollection(bodies, facecolors=colors, edgecolors=colors,
                                     linewidths=0.5, zorder=3))

    vol = data["Volume"].to_numpy()
    show_volume = show_volume and vol.max() > 0

    # --- axes limits with TradingView-like padding / right offset ---
    pad = (h.max() - l.min()) * 0.08
    bottom_pad = (h.max() - l.min()) * (0.25 if show_volume else 0.08)
    y0, y1 = l.min() - bottom_pad, h.max() + pad
    ax.set_ylim(y0, y1)

    # --- volume drawn in the bottom ~20% of the pane, behind the grid like TradingView ---
    if show_volume:
        vol_h = vol / vol.max() * (y1 - y0) * 0.2
        ax.bar(range(n), vol_h, bottom=y0, width=body_w, zorder=1,
               color=[UP_VOL_COLOR if u else DOWN_VOL_COLOR for u in up])
        ax.set_ylim(y0, y1)  # bars must not change the price scale
    ax.set_axisbelow(True)  # grid (z=0.5) < volume (z=1) < candles (z=2-3)
    ax.set_xlim(-1, n + max(3, n * 0.05))

    # --- grid, spines, ticks ---
    ax.grid(True, color=c["grid"], linewidth=1, zorder=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.yaxis.tick_right()
    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=10))
    # hide price-scale labels that would sit under the last-price box
    near = (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.03
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(
        lambda v, _: "" if abs(v - cl[-1]) < near else f"{v:.{dec}f}"))
    pos, labels = _time_labels(data.index, df.attrs.get("interval", "1d"))
    ax.set_xticks(pos)
    ax.set_xticklabels(labels)
    ax.tick_params(axis="both", colors=c["text"], labelsize=10, length=0, pad=8)

    # price-scale and time-scale separators
    ax.axvline(ax.get_xlim()[1], color=c["border"], linewidth=1.5, clip_on=False)
    ax.axhline(ax.get_ylim()[0], color=c["border"], linewidth=1.5, clip_on=False)

    # --- last price dotted line + coloured label on the price scale ---
    last, last_col = cl[-1], colors[-1]
    ax.axhline(last, color=last_col, linewidth=1, linestyle=(0, (1, 2)), zorder=4)
    ax.annotate(f"{last:.{dec}f}", xy=(1, last), xycoords=("axes fraction", "data"),
                xytext=(6, 0), textcoords="offset points", va="center", ha="left",
                fontsize=10, color="white", fontweight="bold", zorder=5,
                annotation_clip=False,
                bbox=dict(boxstyle="square,pad=0.35", fc=last_col, ec=last_col))

    # --- header: symbol · interval · source + OHLC legend ---
    pair = df.attrs.get("pair", "")
    pair_fmt = f"{pair[:3]}/{pair[3:]}" if len(pair) == 6 else pair
    tv_int = TV_INTERVAL_LABEL.get(df.attrs.get("interval", ""), df.attrs.get("interval", ""))
    chg = cl[-1] - (cl[-2] if n > 1 else o[-1])
    chg_pct = chg / (cl[-2] if n > 1 else o[-1]) * 100

    x = 0.012
    y = 0.965
    title = f"{pair_fmt} · {tv_int} · DUKASCOPY"
    t = fig.text(x, y, title, color=c["title"], fontsize=13, va="center")
    fig.canvas.draw()
    x = t.get_window_extent().x1 / fig.bbox.width + 0.008
    fig.text(x - 0.004, y, "●", color=last_col, fontsize=9, va="center")
    x += 0.008
    for label, val in (("O", o[-1]), ("H", h[-1]), ("L", l[-1]), ("C", cl[-1])):
        tl = fig.text(x, y, label, color=c["text"], fontsize=11, va="center")
        fig.canvas.draw()
        x = tl.get_window_extent().x1 / fig.bbox.width + 0.002
        tv = fig.text(x, y, f"{val:.{dec}f}", color=last_col, fontsize=11, va="center")
        fig.canvas.draw()
        x = tv.get_window_extent().x1 / fig.bbox.width + 0.008
    fig.text(x, y, f"{chg:+.{dec}f} ({chg_pct:+.2f}%)", color=last_col, fontsize=11,
             va="center")
    if show_volume:
        tl = fig.text(0.012, y - 0.034, "Vol", color=c["text"], fontsize=11, va="center")
        fig.canvas.draw()
        xv = tl.get_window_extent().x1 / fig.bbox.width + 0.006
        fig.text(xv, y - 0.034, _fmt_volume(vol[-1]), color=last_col, fontsize=11,
                 va="center")

    # faint watermark like TradingView's symbol watermark
    ax.text(0.5, 0.5, pair_fmt, transform=ax.transAxes, ha="center", va="center",
            fontsize=64, color=c["text"], alpha=0.06, fontweight="bold", zorder=1)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=c["bg"])
    plt.close(fig)
    png = buf.getvalue()
    if save_path:
        with open(save_path, "wb") as f:
            f.write(png)
    return png


# --------------------------------------------------------------------------- #
# Main entry point
# --------------------------------------------------------------------------- #

def get_forex_candles(pair: str, interval: str = "1h", period: Optional[str] = "1mo",
                      start=None, end=None, price: str = "bid", day_close: str = "ny",
                      return_chart: bool = False, save_path: Optional[str] = None,
                      theme: str = "light", max_candles: Optional[int] = 200,
                      cache_dir: Optional[str] = None,
                      ) -> Union[pd.DataFrame, Tuple[pd.DataFrame, bytes]]:
    """
    Fetch forex candles from Dukascopy and optionally a TradingView-style chart.

    pair         e.g. "EURUSD", "GBP/JPY", "usd-jpy"
    interval     1m 2m 3m 5m 10m 15m 30m 45m 1h 2h 3h 4h 6h 12h 1d 1wk 1mo
    period       1d 5d 1wk 1mo 3mo 6mo 1y 2y 5y 10y 20y ytd (ignored if start is given)
    start, end   optional dates ("2023-01-01" or datetime, UTC); end defaults to now
    price        "bid" (default, matches TradingView FX charts), "ask", "mid" or "both"
    day_close    daily candles close at 5pm New York ("ny", default) or midnight UTC ("utc")
    return_chart if True, returns (df, png_bytes)
    save_path    if given, the PNG is also written to this file (implies a chart)
    theme        "light" (default, TradingView light mode) or "dark"
    max_candles  only the last N candles are drawn (None = all); data is never cut
    cache_dir    folder to cache downloads as CSV so repeated backtests skip the download
    """
    df = fetch_candles(pair, interval, period, start=start, end=end, price=price,
                       day_close=day_close, cache_dir=cache_dir)
    if return_chart or save_path:
        png = plot_tradingview(df, theme=theme, max_candles=max_candles, save_path=save_path)
        return (df, png) if return_chart else df
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fetch forex candles from Dukascopy")
    ap.add_argument("pair", help="e.g. EURUSD, GBPJPY, EUR/USD")
    ap.add_argument("-i", "--interval", default="1h")
    ap.add_argument("-p", "--period", default="1mo")
    ap.add_argument("--start", help="start date, e.g. 2023-01-01 (overrides --period)")
    ap.add_argument("--end", help="end date, e.g. 2023-12-31 (default: now)")
    ap.add_argument("--price", choices=["bid", "ask", "mid", "both"], default="bid")
    ap.add_argument("--day-close", choices=["ny", "utc"], default="ny",
                    help="daily candles close at 5pm New York (default) or midnight UTC")
    ap.add_argument("--chart", metavar="FILE.png", help="save a TradingView-style chart")
    ap.add_argument("--theme", choices=THEMES, default="light")
    ap.add_argument("--max-candles", type=int, default=200)
    ap.add_argument("--csv", metavar="FILE.csv", help="save candles to CSV")
    ap.add_argument("--cache-dir", help="cache downloads in this folder")
    a = ap.parse_args()

    data = get_forex_candles(a.pair, a.interval, a.period, start=a.start, end=a.end,
                             price=a.price, day_close=a.day_close, save_path=a.chart, theme=a.theme,
                             max_candles=a.max_candles, cache_dir=a.cache_dir)
    print(data.tail(10))
    print(f"{len(data)} candles from {data.index[0]} to {data.index[-1]} (UTC)")
    if a.csv:
        data.to_csv(a.csv)
        print(f"Candles saved to {a.csv}")
    if a.chart:
        print(f"Chart saved to {a.chart}")
