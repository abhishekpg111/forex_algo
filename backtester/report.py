"""
Build a self-contained HTML report for a backtest.

Charts use TradingView Lightweight Charts (Apache-2.0, bundled in ./assets), so the
report looks like TradingView and works offline.
"""

from __future__ import annotations

import html
import json
import math
import os
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from .metrics import FORMATS, SECTIONS, format_value

if TYPE_CHECKING:
    from .result import BacktestResult

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
# Indicator line colours, assigned in this fixed order (validated for colour-blind
# separation); any further indicators are drawn in neutral gray.
SERIES_COLORS = ["#2962FF", "#FF6D00", "#9C27B0", "#00ACC1"]
EXTRA_COLOR = "#787B86"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
TV_INTERVAL = {"1m": "1m", "2m": "2m", "3m": "3m", "5m": "5m", "10m": "10m", "15m": "15m",
               "30m": "30m", "45m": "45m", "1h": "1h", "2h": "2h", "3h": "3h", "4h": "4h",
               "6h": "6h", "12h": "12h", "1d": "1D", "1wk": "1W", "1mo": "1M"}


def _utc(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return index.tz_convert("UTC") if index.tz is not None else index.tz_localize("UTC")


def _unix(index: pd.DatetimeIndex, tz: str = "UTC") -> list[int]:
    """Unix seconds, shifted so the chart (which always shows UTC) displays local `tz` time."""
    idx = _utc(pd.DatetimeIndex(index))
    secs = idx.as_unit("ns").asi8 // 1_000_000_000
    if tz != "UTC":
        local = idx.tz_convert(tz)
        offset = (local.tz_localize(None) - idx.tz_localize(None)).total_seconds().astype("int64")
        secs = secs + np.asarray(offset)
    return [int(x) for x in secs]


def _local(ts, tz: str) -> pd.Timestamp:
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tzinfo is None else t
    return t.tz_convert(tz)


def _tz_label(tz: str, sample) -> str:
    if tz == "UTC":
        return "UTC"
    abbr = _local(sample, tz).strftime("%Z")
    return abbr if abbr and not abbr.startswith(("+", "-")) else tz


def _hex_rgba(color: str, alpha: float) -> str:
    c = color.lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def _clean(values, decimals: int = 6) -> list:
    out = []
    for v in values:
        if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
            out.append(None)
        else:
            out.append(round(float(v), decimals))
    return out


def _json(obj) -> str:
    return json.dumps(obj, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")


def _esc(x) -> str:
    return html.escape(str(x))


def _chart_payload(r: "BacktestResult", max_candles: int, tz: str = "UTC") -> dict:
    df = r.data
    n = len(df)
    k = max(1, math.ceil(n / max_candles))
    group = np.arange(n) // k
    if k > 1:
        g = df.groupby(group)
        bars = pd.DataFrame({"Open": g["Open"].first(), "High": g["High"].max(),
                             "Low": g["Low"].min(), "Close": g["Close"].last(),
                             "Volume": g["Volume"].sum()})
        bars.index = df.index[np.searchsorted(group, bars.index)]
    else:
        bars = df
    times = _unix(bars.index, tz)
    d = r.decimals + 1

    def reduce(arr: np.ndarray) -> list:
        if k == 1:
            return _clean(arr, 8)
        return _clean(pd.Series(arr).groupby(group).last().to_numpy(), 8)

    inds, color_i = [], 0
    for ind in r.indicators:
        color = ind.color
        if color is None:
            color = SERIES_COLORS[color_i] if color_i < len(SERIES_COLORS) else EXTRA_COLOR
            color_i += 1
        inds.append({"name": ind.name, "overlay": bool(ind.overlay), "color": color,
                     "values": reduce(ind.values)})

    markers = []
    show_text = len(r.trades) <= 60
    for t in r.trades.itertuples():
        e_bar, x_bar = int(t.EntryBar) // k, int(t.ExitBar) // k
        long_ = t.Side == "Long"
        markers.append({"time": times[e_bar], "position": "belowBar" if long_ else "aboveBar",
                        "color": "#089981" if long_ else "#F23645",
                        "shape": "arrowUp" if long_ else "arrowDown",
                        "text": (f"{'Buy' if long_ else 'Sell'} {t.Lots:g}" if show_text else ""),
                        "id": f"e{t.ID}"})
        markers.append({"time": times[x_bar], "position": "atPriceMiddle",
                        "price": round(float(t.ExitPrice), r.decimals + 1), "size": 0.6,
                        "color": "#787B86", "shape": "circle",
                        "text": (f"{t.Pips:+.1f}p" if show_text else ""), "id": f"x{t.ID}"})
    markers.sort(key=lambda m: m["time"])

    boxes = []
    utc_index = _utc(df.index)
    def bar_of(ts):
        t = _local(ts, "UTC")
        return int(utc_index.searchsorted(t, side="left")) // k
    for bi, b in enumerate(r.boxes):
        color = b.color or SERIES_COLORS[0]
        boxes.append({"s": bar_of(b.start), "e": bar_of(b.end), "top": b.top, "bottom": b.bottom,
                      "x": bar_of(b.extend_to) if b.extend_to is not None else None,
                      "label": b.label or "", "color": color, "fill": _hex_rgba(color, 0.10)})

    eq = r.equity
    step = max(1, math.ceil(len(eq) / 6000))
    sel = np.r_[np.arange(0, len(eq), step), len(eq) - 1]
    sel = np.unique(sel)
    return {
        "group": k,
        "t": times, "o": _clean(bars["Open"], d), "h": _clean(bars["High"], d),
        "l": _clean(bars["Low"], d), "c": _clean(bars["Close"], d),
        "v": _clean(bars["Volume"], 2),
        "indicators": inds, "markers": markers,
        "eq_t": [int(x) for x in np.array(_unix(eq.index, tz))[sel]],
        "boxes": boxes,
        "eq": _clean(eq["Equity"].to_numpy()[sel], 2),
        "dd": _clean(eq["DrawdownPct"].to_numpy()[sel], 3),
        "decimals": r.decimals,
        "currency": r.currency,
    }


def _kpis(r: "BacktestResult") -> str:
    s, cur = r.stats, r.currency
    tiles = [
        ("Net profit", format_value(s["Net profit"], "money", cur),
         format_value(s["Return %"], "pct") + " return"),
        ("Max drawdown", format_value(s["Max drawdown %"], "pct"),
         format_value(s["Max drawdown"], "money", cur)),
        ("Win rate", format_value(s["Win rate %"], "pct"),
         f"{format_value(s['Total trades'], 'int')} trades"),
        ("Profit factor", format_value(s["Profit factor"], "ratio"),
         "gross profit ÷ gross loss"),
        ("Sharpe ratio", format_value(s["Sharpe ratio"], "ratio"), "annualised, daily returns"),
        ("Expectancy", format_value(s["Expectancy (R)"], "ratio") + " R",
         format_value(s["Expectancy"], "money", cur) + " per trade"),
    ]
    return "".join(f'<div class="kpi"><div class="kpi-label">{_esc(a)}</div>'
                   f'<div class="kpi-value">{_esc(b)}</div><div class="kpi-sub">{_esc(c)}</div></div>'
                   for a, b, c in tiles)


def _stats_tables(r: "BacktestResult") -> str:
    out = []
    for sec, items in SECTIONS.items():
        rows = "".join(f"<tr><td>{_esc(name)}</td><td class='num'>"
                       f"{_esc(format_value(r.stats.get(name), kind, r.currency))}</td></tr>"
                       for name, kind in items)
        out.append(f'<div class="card stats"><h3>{_esc(sec)}</h3><table>{rows}</table></div>')
    return "".join(out)


def _monthly_table(r: "BacktestResult") -> str:
    m = r.monthly
    if m.empty:
        return "<p class='muted'>Not enough data.</p>"
    vals = m[list(range(1, 13))].to_numpy(dtype=float)
    finite = np.abs(vals[~np.isnan(vals)])
    vmax = max(float(finite.max()) if len(finite) else 1.0, 0.5)
    head = "".join(f"<th>{mn}</th>" for mn in MONTHS) + "<th>Year</th>"
    body = []
    for year, row in m.iterrows():
        cells = []
        for mi in range(1, 13):
            v = row[mi]
            if pd.isna(v):
                cells.append("<td class='empty'></td>")
                continue
            a = min(abs(v) / vmax, 1) * 0.55 + 0.06
            bg = f"rgba(8,153,129,{a:.2f})" if v > 0 else (f"rgba(242,54,69,{a:.2f})" if v < 0 else "#efefef")
            cells.append(f"<td style='background:{bg}' title='{MONTHS[mi-1]} {year}: {v:+.2f}%'>{v:+.1f}%</td>")
        yv = row["Year"]
        cells.append(f"<td class='year'>{'' if pd.isna(yv) else f'{yv:+.1f}%'}</td>")
        body.append(f"<tr><th>{year}</th>{''.join(cells)}</tr>")
    return f"<table class='monthly'><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def _trades_table(r: "BacktestResult", tz: str = "UTC") -> str:
    if r.trades.empty:
        return "<p class='muted'>No trades.</p>"
    d, cur, k = r.decimals, r.currency, 1
    rows = []
    for t in r.trades.itertuples():
        pl_cls = "pos" if t.PnL > 0 else "neg" if t.PnL < 0 else ""
        r_txt = "—" if pd.isna(t.R) else f"{t.R:+.2f}"
        rows.append(
            f"<tr data-e='{int(t.EntryBar)}' data-x='{int(t.ExitBar)}'>"
            f"<td class='num'>{t.ID}</td>"
            f"<td><span class='side {t.Side.lower()}'>{t.Side}</span></td>"
            f"<td class='num'>{t.Lots:.2f}</td>"
            f"<td>{_local(t.EntryTime, tz):%Y-%m-%d %H:%M}</td><td class='num'>{t.EntryPrice:.{d}f}</td>"
            f"<td>{_local(t.ExitTime, tz):%Y-%m-%d %H:%M}</td><td class='num'>{t.ExitPrice:.{d}f}</td>"
            f"<td>{_esc(t.ExitReason)}</td>"
            f"<td class='num {pl_cls}'>{t.Pips:+.1f}</td>"
            f"<td class='num {pl_cls}'>{t.PnL:+,.2f}</td>"
            f"<td class='num'>{r_txt}</td>"
            f"<td class='num'>{_esc(format_value(t.Duration, 'duration'))}</td></tr>")
    head = ("<th>#</th><th>Side</th><th>Lots</th><th>Entry time</th><th>Entry</th><th>Exit time</th>"
            f"<th>Exit</th><th>Exit reason</th><th>Pips</th><th>P&amp;L ({_esc(cur)})</th><th>R</th><th>Duration</th>")
    return (f"<div class='table-wrap'><table class='trades'><thead><tr>{head}</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")


def _rejected_table(r: "BacktestResult") -> str:
    if r.rejected.empty:
        return ""
    counts = r.rejected.groupby("reason").size().sort_values(ascending=False)
    rows = "".join(f"<tr><td>{_esc(reason)}</td><td class='num'>{n}</td></tr>" for reason, n in counts.items())
    return (f"<section class='card'><h2>Rejected orders</h2><p class='muted'>Orders the engine refused, "
            f"grouped by reason.</p><table class='plain'><tr><th>Reason</th><th>Count</th></tr>{rows}</table></section>")


def build_report(r: "BacktestResult", tz: str = "UTC", max_chart_candles: int = 80_000) -> str:
    with open(os.path.join(ASSETS, "lightweight-charts.standalone.production.js"), encoding="utf-8") as f:
        lwc = f.read()
    payload = _chart_payload(r, max_chart_candles, tz)
    tzl = _tz_label(tz, r.stats["Start"])
    pair = f"{r.pair[:3]}/{r.pair[3:]}"
    tf = TV_INTERVAL.get(r.interval or "", r.interval or "")
    s, st = r.stats, r.settings
    params = ", ".join(f"{k} = {v}" for k, v in r.params.items()) or "none"
    costs = (f"Starting balance {format_value(st['cash'], 'money', r.currency)} · leverage 1:{st['leverage']:g} · "
             f"commission {st['commission_per_lot']:g} {r.currency} per lot per side · "
             f"median spread {st['median_spread_pips']:.1f} pips"
             + (" (fixed)" if st.get("spread_pips") is not None else " (real bid/ask per candle)"))
    group_note = (f"<p class='muted note'>The chart combines every {payload['group']} candles into one "
                  f"to stay fast; statistics use every candle.</p>" if payload["group"] > 1 else "")
    desc = _esc(r.strategy_doc.splitlines()[0]) if r.strategy_doc else ""

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(r.strategy_name)} · {_esc(pair)} {_esc(tf)} · Backtest report</title>
<style>
:root {{ --ink:#131722; --muted:#6A6D78; --line:#E0E3EB; --grid:#F0F3FA; --bg:#F8F9FD; --card:#FFFFFF;
  --up:#089981; --down:#F23645; --up-text:#06735F; --down-text:#C9182A; --accent:#2962FF; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink);
  font:14px/1.45 -apple-system,BlinkMacSystemFont,"Trebuchet MS",Roboto,Ubuntu,sans-serif; }}
.wrap {{ max-width:1320px; margin:0 auto; padding:24px; }}
header h1 {{ font-size:22px; margin:0 0 4px; font-weight:600; }}
header .sub {{ color:var(--muted); }}
.chips {{ margin:10px 0 0; display:flex; flex-wrap:wrap; gap:6px; }}
.chip {{ background:#fff; border:1px solid var(--line); border-radius:4px; padding:2px 8px; font-size:12px; color:var(--muted); }}
.chip b {{ color:var(--ink); font-weight:600; }}
.kpis {{ display:grid; grid-template-columns:repeat(6,1fr); gap:12px; margin:20px 0; }}
.kpi {{ background:var(--card); border:1px solid var(--line); border-radius:6px; padding:12px 14px; }}
.kpi-label {{ font-size:12px; color:var(--muted); }}
.kpi-value {{ font-size:22px; font-weight:600; margin:2px 0; font-variant-numeric:tabular-nums; }}
.kpi-sub {{ font-size:12px; color:var(--muted); }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:6px; padding:16px; margin-bottom:16px; }}
h2 {{ font-size:16px; margin:0 0 10px; font-weight:600; }}
h3 {{ font-size:14px; margin:0 0 8px; font-weight:600; }}
.chart-box {{ position:relative; }}
#price {{ height:620px; }} #equity {{ height:260px; }} #dd {{ height:150px; }}
.legend {{ position:absolute; top:6px; left:8px; z-index:3; font-size:12px; pointer-events:none;
  background:rgba(255,255,255,.85); padding:2px 4px; border-radius:3px; }}
.legend .row {{ white-space:nowrap; }}
.legend .sym {{ font-size:13px; }}
.legend .sw {{ display:inline-block; width:10px; height:2px; vertical-align:middle; margin-right:4px; }}
.legend .val {{ font-variant-numeric:tabular-nums; }}
.stats-grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:16px; }}
.stats {{ margin:0; }}
.stats table {{ width:100%; border-collapse:collapse; }}
.stats td {{ padding:5px 0; border-bottom:1px solid var(--grid); }}
.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
.monthly {{ border-collapse:separate; border-spacing:2px; width:100%; font-size:12px; }}
.monthly th {{ color:var(--muted); font-weight:500; padding:4px; }}
.monthly td {{ text-align:center; padding:6px 2px; border-radius:3px; font-variant-numeric:tabular-nums; }}
.monthly td.empty {{ background:transparent; }}
.monthly td.year {{ font-weight:600; background:#F0F3FA; }}
.table-wrap {{ max-height:520px; overflow:auto; border:1px solid var(--line); border-radius:4px; }}
table.trades {{ width:100%; border-collapse:collapse; font-size:12.5px; }}
.trades th {{ position:sticky; top:0; background:#F0F3FA; text-align:left; padding:7px 8px; font-weight:600; white-space:nowrap; }}
.trades td {{ padding:6px 8px; border-top:1px solid var(--grid); white-space:nowrap; }}
.trades tbody tr {{ cursor:pointer; }}
.trades tbody tr:hover {{ background:#F0F3FA; }}
.pos {{ color:var(--up-text); }} .neg {{ color:var(--down-text); }}
.side {{ font-size:11px; padding:1px 6px; border-radius:3px; font-weight:600; }}
.side.long {{ background:rgba(8,153,129,.12); color:var(--up-text); }}
.side.short {{ background:rgba(242,54,69,.12); color:var(--down-text); }}
table.plain {{ border-collapse:collapse; }} table.plain td, table.plain th {{ padding:4px 12px 4px 0; text-align:left; }}
.muted {{ color:var(--muted); }} .note {{ font-size:12px; margin:6px 0 0; }}
footer {{ color:var(--muted); font-size:12px; margin-top:8px; }}
footer ul {{ margin:6px 0; padding-left:18px; }}
footer a {{ color:var(--accent); }}
@media (max-width:1000px) {{ .kpis {{ grid-template-columns:repeat(3,1fr); }} .stats-grid {{ grid-template-columns:1fr; }} }}
</style></head>
<body><div class="wrap">
<header>
  <h1>{_esc(r.strategy_name)} · {_esc(pair)} · {_esc(tf)}</h1>
  <div class="sub">{desc}{' · ' if desc else ''}{_esc(format_value(_local(s['Start'], tz), 'date'))} → {_esc(format_value(_local(s['End'], tz), 'date'))} {_esc(tzl)}</div>
  <div class="chips"><span class="chip">Parameters: <b>{_esc(params)}</b></span>
  <span class="chip">{_esc(costs)}</span></div>
</header>

<div class="kpis">{_kpis(r)}</div>

<section class="card">
  <h2>Price and trades</h2>
  <div class="chart-box"><div id="price-legend" class="legend"></div><div id="price"></div></div>
  {group_note}
  <p class="muted note">Bid prices, times in {_esc(tzl)}. ▲ buy and ▼ sell entries, ● exits. Click a row in the trade list to jump to that trade.</p>
</section>

<section class="card">
  <h2>Equity</h2>
  <div class="chart-box"><div id="equity-legend" class="legend"></div><div id="equity"></div></div>
  <h3 style="margin-top:14px">Drawdown</h3>
  <div class="chart-box"><div id="dd-legend" class="legend"></div><div id="dd"></div></div>
</section>

<section class="stats-grid" style="margin-bottom:16px">{_stats_tables(r)}</section>

<section class="card"><h2>Monthly returns</h2>{_monthly_table(r)}</section>

<section class="card" id="trades-card"><h2>Trades <span class="muted" style="font-weight:400;font-size:13px">· times in {_esc(tzl)}</span></h2>{_trades_table(r, tz)}</section>

{_rejected_table(r)}

<footer>
  <b>How this backtest works</b>
  <ul>
    <li>Signals use completed candles; orders fill at the next candle's open. Buys fill at the ask and sells at the bid, so each candle's real spread is paid.</li>
    <li>If a candle reaches both the stop-loss and the take-profit, the stop-loss is assumed to come first. Gaps past a level fill at the candle's open.</li>
    <li>Not included: overnight swap fees, extra slippage, partial fills. Profits are converted to {_esc(r.currency)} at each candle's rate.</li>
    <li>Past performance does not guarantee future results.</li>
  </ul>
  Charts by <a href="https://www.tradingview.com/lightweight-charts/" target="_blank" rel="noopener">TradingView Lightweight Charts™</a> (Apache License 2.0).
</footer>
</div>

<script>{lwc}</script>
<script>
const D = {_json(payload)};
const L = LightweightCharts;
const FONT = '-apple-system,BlinkMacSystemFont,"Trebuchet MS",Roboto,Ubuntu,sans-serif';
const base = {{
  autoSize: true,
  layout: {{ background: {{ type: 'solid', color: '#FFFFFF' }}, textColor: '#131722', fontFamily: FONT,
            panes: {{ separatorColor: '#E0E3EB' }} }},
  grid: {{ vertLines: {{ color: '#F0F3FA' }}, horzLines: {{ color: '#F0F3FA' }} }},
  rightPriceScale: {{ borderColor: '#E0E3EB' }},
  timeScale: {{ borderColor: '#E0E3EB', timeVisible: true, secondsVisible: false, rightOffset: 5 }},
  crosshair: {{ mode: L.CrosshairMode.Normal }},
}};
const fmt = (v, d) => v == null ? '—' : v.toFixed(d);
const DAYS = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
// chart times are already shifted to the report's timezone, so read them as UTC
const when = t => {{ const d = new Date(t * 1000);
  return `${{DAYS[d.getUTCDay()]}} ${{String(d.getUTCDate()).padStart(2,'0')}} ${{MON[d.getUTCMonth()]}} ${{d.getUTCFullYear()}} ` +
         `${{String(d.getUTCHours()).padStart(2,'0')}}:${{String(d.getUTCMinutes()).padStart(2,'0')}}`; }};

// ---------------- price chart ----------------
const price = L.createChart(document.getElementById('price'), base);
const candles = price.addSeries(L.CandlestickSeries, {{
  upColor: '#089981', downColor: '#F23645', borderVisible: false,
  wickUpColor: '#089981', wickDownColor: '#F23645',
  priceFormat: {{ type: 'price', precision: D.decimals, minMove: Math.pow(10, -D.decimals) }},
}});
candles.setData(D.t.map((t, i) => ({{ time: t, open: D.o[i], high: D.h[i], low: D.l[i], close: D.c[i] }})));
const vol = price.addSeries(L.HistogramSeries, {{ priceScaleId: 'vol', priceFormat: {{ type: 'volume' }},
  lastValueVisible: false, priceLineVisible: false }});
vol.priceScale().applyOptions({{ scaleMargins: {{ top: 0.82, bottom: 0 }} }});
vol.setData(D.t.map((t, i) => ({{ time: t, value: D.v[i],
  color: D.c[i] >= D.o[i] ? 'rgba(8,153,129,0.35)' : 'rgba(242,54,69,0.35)' }})));
L.createSeriesMarkers(candles, D.markers);

// shaded boxes drawn by the strategy (e.g. session ranges)
class BoxesPrimitive {{
  constructor(boxes) {{ this.boxes = boxes; }}
  attached(p) {{ this.chart = p.chart; this.series = p.series; }}
  updateAllViews() {{}}
  paneViews() {{
    return [{{ zOrder: () => 'bottom', renderer: () => ({{ draw: t => this.draw(t) }}) }}];
  }}
  draw(target) {{
    target.useBitmapCoordinateSpace(scope => {{
      const ctx = scope.context, hr = scope.horizontalPixelRatio, vr = scope.verticalPixelRatio;
      const ts = this.chart.timeScale(), vis = ts.getVisibleLogicalRange();
      if (!vis) return;
      // left edge of bar `idx` (the library only converts whole bar numbers)
      const half = ts.options().barSpacing / 2;
      const edge = idx => {{ const x = ts.logicalToCoordinate(idx); return x == null ? null : x - half; }};
      const drawn = [];
      for (const b of this.boxes) {{
        const last = b.x != null ? b.x : b.e;
        if (last < vis.from - 2 || b.s > vis.to + 2) continue;
        const x1 = edge(b.s), x2 = edge(b.e);
        const y1 = this.series.priceToCoordinate(b.top), y2 = this.series.priceToCoordinate(b.bottom);
        if ([x1, x2, y1, y2].some(v => v == null)) continue;
        ctx.fillStyle = b.fill;
        ctx.fillRect(x1 * hr, y1 * vr, (x2 - x1) * hr, (y2 - y1) * vr);
        ctx.strokeStyle = b.color; ctx.lineWidth = Math.max(1, Math.round(hr));
        ctx.setLineDash([]);
        ctx.strokeRect(x1 * hr, y1 * vr, (x2 - x1) * hr, (y2 - y1) * vr);
        if (b.x != null) {{
          const xe = edge(b.x);
          if (xe != null) {{
            ctx.setLineDash([4 * hr, 3 * hr]);
            ctx.beginPath();
            ctx.moveTo(x2 * hr, y1 * vr); ctx.lineTo(xe * hr, y1 * vr);
            ctx.moveTo(x2 * hr, y2 * vr); ctx.lineTo(xe * hr, y2 * vr);
            ctx.stroke(); ctx.setLineDash([]);
          }}
        }}
        const room = (b.x != null ? (edge(b.x) ?? x2) : x2) - x1;   // label may run along the extension
        if (b.label && room > 30) {{
          ctx.font = `${{11 * vr}}px ${{FONT}}`; ctx.fillStyle = '#131722';
          // above the box; below it if that would overlap a label already drawn
          const w = ctx.measureText(b.label).width / hr, lx = x1 + 4;
          const hits = y => drawn.some(r => lx < r.x + r.w && r.x < lx + w && y - 11 < r.y && r.y - 11 < y);
          const ly = hits(y1 - 4) ? y2 + 13 : y1 - 4;
          ctx.fillText(b.label, lx * hr, ly * vr);
          drawn.push({{ x: lx, y: ly, w }});
        }}
      }}
    }});
  }}
}}
if (D.boxes.length) candles.attachPrimitive(new BoxesPrimitive(D.boxes));

let pane = 0;
const lines = D.indicators.map(ind => {{
  const p = ind.overlay ? 0 : ++pane;
  const s = price.addSeries(L.LineSeries, {{ color: ind.color, lineWidth: 2, priceLineVisible: false,
    lastValueVisible: !ind.overlay, crosshairMarkerVisible: false,
    priceFormat: ind.overlay ? {{ type: 'price', precision: D.decimals, minMove: Math.pow(10, -D.decimals) }}
                             : {{ type: 'price', precision: 2, minMove: 0.01 }} }}, p);
  s.setData(D.t.map((t, i) => ind.values[i] == null ? {{ time: t }} : {{ time: t, value: ind.values[i] }}));
  return {{ ind, s, pane: p }};
}});
const panes = price.panes();
if (panes.length > 1) {{
  panes[0].setStretchFactor(3);
  for (let i = 1; i < panes.length; i++) panes[i].setStretchFactor(1);
}}

const pl = document.getElementById('price-legend');
function priceLegend(i) {{
  if (i == null || i < 0) i = D.t.length - 1;
  const up = D.c[i] >= D.o[i];
  const col = up ? '#06735F' : '#C9182A';
  let h = `<div class="row sym">{_esc(pair)} · {_esc(tf)} · Bid · <b>${{when(D.t[i])}} {_esc(tzl)}</b> &nbsp;` +
    ['O','H','L','C'].map((k, j) => `${{k}} <span class="val" style="color:${{col}}">${{fmt([D.o,D.h,D.l,D.c][j][i], D.decimals)}}</span>`).join(' ') + '</div>';
  for (const {{ ind }} of lines) {{
    const v = ind.values[i];
    h += `<div class="row"><span class="sw" style="background:${{ind.color}}"></span>${{ind.name}} ` +
         `<span class="val">${{fmt(v, ind.overlay ? D.decimals : 2)}}</span></div>`;
  }}
  pl.innerHTML = h;
}}
const tIndex = new Map(D.t.map((t, i) => [t, i]));
price.subscribeCrosshairMove(p => priceLegend(p.time != null ? tIndex.get(p.time) : null));
priceLegend(null);

// ---------------- equity & drawdown ----------------
const money = v => v.toLocaleString(undefined, {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }});
const fullView = {{ ...base, timeScale: {{ ...base.timeScale, minBarSpacing: 0.001, rightOffset: 0 }} }};
const eqChart = L.createChart(document.getElementById('equity'), fullView);
const eqS = eqChart.addSeries(L.AreaSeries, {{ lineColor: '#2962FF', lineWidth: 2,
  topColor: 'rgba(41,98,255,0.18)', bottomColor: 'rgba(41,98,255,0.02)',
  priceFormat: {{ type: 'custom', formatter: money, minMove: 0.01 }}, priceLineVisible: false }});
eqS.setData(D.eq_t.map((t, i) => ({{ time: t, value: D.eq[i] }})));
const ddChart = L.createChart(document.getElementById('dd'), fullView);
const ddS = ddChart.addSeries(L.AreaSeries, {{ lineColor: '#F23645', lineWidth: 2,
  topColor: 'rgba(242,54,69,0.02)', bottomColor: 'rgba(242,54,69,0.22)', invertFilledArea: true,
  priceFormat: {{ type: 'custom', formatter: v => v.toFixed(2) + '%', minMove: 0.01 }}, priceLineVisible: false }});
ddS.setData(D.eq_t.map((t, i) => ({{ time: t, value: D.dd[i] }})));
eqChart.timeScale().fitContent(); ddChart.timeScale().fitContent();
let syncing = false;
const sync = (a, b) => a.timeScale().subscribeVisibleLogicalRangeChange(r => {{
  if (syncing || !r) return; syncing = true; b.timeScale().setVisibleLogicalRange(r); syncing = false; }});
sync(eqChart, ddChart); sync(ddChart, eqChart);
const eqIndex = new Map(D.eq_t.map((t, i) => [t, i]));
const dateTxt = t => new Date(t * 1000).toISOString().slice(0, 16).replace('T', ' ');
function eqLegend(i) {{
  if (i == null) i = D.eq.length - 1;
  document.getElementById('equity-legend').innerHTML =
    `<div class="row">Equity <span class="val"><b>${{money(D.eq[i])}} ${{D.currency}}</b></span> · ${{dateTxt(D.eq_t[i])}} {_esc(tzl)}</div>`;
  document.getElementById('dd-legend').innerHTML =
    `<div class="row">Drawdown <span class="val"><b>${{D.dd[i].toFixed(2)}}%</b></span></div>`;
}}
eqChart.subscribeCrosshairMove(p => eqLegend(p.time != null ? eqIndex.get(p.time) : null));
ddChart.subscribeCrosshairMove(p => eqLegend(p.time != null ? eqIndex.get(p.time) : null));
eqLegend(null);

// ---------------- trade list → chart ----------------
document.querySelectorAll('table.trades tbody tr').forEach(tr => tr.addEventListener('click', () => {{
  const e = Math.floor(+tr.dataset.e / D.group), x = Math.floor(+tr.dataset.x / D.group);
  const pad = Math.max(20, (x - e) * 0.6);
  price.timeScale().setVisibleLogicalRange({{ from: e - pad, to: x + pad }});
  document.getElementById('price').scrollIntoView({{ behavior: 'smooth', block: 'center' }});
}}));
// start zoomed to the latest ~300 candles, like TradingView
if (D.t.length > 300) price.timeScale().setVisibleLogicalRange({{ from: D.t.length - 300, to: D.t.length + 5 }});
else price.timeScale().fitContent();
</script>
</body></html>"""
