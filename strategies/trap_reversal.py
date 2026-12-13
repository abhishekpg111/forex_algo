"""
Trap reversal: trade against trapped traders at the edge of a range.

A named level (Asian range, Box 2, previous session, recent swing high/low) is swept
and a candle closes back inside within `trap_bars` candles. Wait for a tight block of
`block_bars` candles after the trap, then a limit at the block edge, stop beyond the
trap wick + spread + buffer, target at a fixed R or at the next opposing level.

Times are IST winter times and follow UK daylight saving (as in SessionBoxBias).
"""
from collections import deque

import numpy as np
import pandas as pd

from backtester import Strategy

IST = "Asia/Kolkata"


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


class TrapReversal(Strategy):
    """Fade a fast sweep of a named level (trap) from a consolidation block; optional Box 2 bias filter."""

    _timezone = IST

    # ---- clock (IST, winter; shifts one hour earlier in UK summer time) -----------------
    session_start = "06:30"     # Asian range (Box 1) from here to box1_end
    box1_end = "10:30"
    box2_end = "11:30"
    trade_start = "10:30"       # first entry
    entry_cutoff = "16:00"      # no new entries after
    close_time = "19:00"        # everything closed
    dst_zone = "Europe/London"

    # ---- trap ---------------------------------------------------------------------------
    levels = "asia,box2,prev,swing"   # which levels can be swept
    trap_bars = 3               # back inside within this many 5m candles (else acceptance)
    swing_bars = 36             # swing high/low = highest/lowest of +-36 candles (3h each side, 30m structure)
    reclaim_body_atr = 0.0      # reclaim candle body >= this x ATR (0 = off)

    # ---- block & entry --------------------------------------------------------------------
    block = "dynamic"           # "dynamic": wait for a block; "none": enter on the reclaim close
    block_bars = 5
    block_atr = 1.5             # block range (high - low) <= this x ATR(14)
    block_window = 24           # block must complete within this many candles after the trap
    fill_bars = 12              # unfilled limit is cancelled after this many candles
    stop_buffer_pips = 1.0      # stop = wick + spread + buffer

    # ---- filters -------------------------------------------------------------------------
    box2_bias = "off"           # "with": only the SessionBoxBias direction; "against"; "off"
    middle_pct = 0.20
    structure = "any"           # "with": only with the 30m trend; "against"; "any"
    edge_frac = 0.0             # >0: shorts only in the top edge_frac of the 3-day range (longs bottom)
    min_space_rr = 2.0          # next opposing level at least this many R away

    # ---- target & management --------------------------------------------------------------
    target = "rr"               # "rr": fixed rr; "level": 1.5 pips before the next opposing level
    rr = 3.0
    max_rr = 4.0                # level target capped here
    manage = "fixed"            # "fixed": SL/TP only; "2r": at 2R keep (stop to +1R) if fast, else close
    momentum_bars = 12          # 2R reached within this many candles = momentum
    time_stop_bars = 0          # >0: close after this many candles if below +1R (36 = 3h)
    risk = 0.01

    # -------------------------------------------------------------------------------------
    def init(self):
        idx = self.data.index.tz_convert(IST)
        utc = idx.tz_convert("UTC").tz_localize(None)
        off = (idx.tz_convert(self.dst_zone).tz_localize(None) - utc) // pd.Timedelta(minutes=1)
        std = min(pd.Timestamp(f"2001-{m}-15", tz=self.dst_zone).utcoffset() for m in (1, 7)) // pd.Timedelta(minutes=1)
        dst = np.asarray(off - std, dtype="int64")
        start = _minutes(self.session_start)
        shifted = idx + pd.to_timedelta(dst, unit="min") - pd.Timedelta(minutes=start)
        self._sess = np.asarray(shifted.normalize().tz_localize(None).as_unit("ns").asi8)
        self._min = np.asarray(shifted.hour * 60 + shifted.minute)
        self._dst = dst
        rel = lambda t: (_minutes(t) - start) % 1440
        self._b1, self._b2 = rel(self.box1_end), rel(self.box2_end)
        self._t0, self._cut, self._close = rel(self.trade_start), rel(self.entry_cutoff), rel(self.close_time)

        H, L, C = (np.asarray(self.data.High, float), np.asarray(self.data.Low, float),
                   np.asarray(self.data.Close, float))
        self._H, self._L, self._C = H, L, C
        self._O = np.asarray(self.data.Open, float)
        self._askC = np.asarray(self.data.AskClose, float) if hasattr(self.data, "AskClose") else C
        prev_c = np.r_[C[0], C[:-1]]
        tr = np.maximum(H - L, np.maximum(abs(H - prev_c), abs(L - prev_c)))
        self._atr = pd.Series(tr).rolling(14, min_periods=1).mean().to_numpy()
        ema = pd.Series(C).ewm(span=300, adjust=False).mean().to_numpy()     # ~EMA50 on 30m
        self._trend = np.sign(ema - np.r_[np.full(72, ema[0]), ema[:-72]])   # slope over 6h
        k = self.swing_bars
        hi_c = pd.Series(H).rolling(2 * k + 1, center=True).max().to_numpy()
        lo_c = pd.Series(L).rolling(2 * k + 1, center=True).min().to_numpy()
        # a swing at bar j is known only at bar j + k
        self._ph = {j + k: H[j] for j in np.flatnonzero(hi_c == H)}
        self._pl = {j + k: L[j] for j in np.flatnonzero(lo_c == L)}
        self._swings = deque()                 # (confirm bar, price, +1 high / -1 low)
        self._use = set(x.strip() for x in self.levels.split(",") if x.strip())
        self._hist = deque(maxlen=3)           # (high, low) of the last 3 sessions
        self._cur = None
        self._loss_today = False

    # ---- session ------------------------------------------------------------------------
    def _new_session(self, key):
        if self._cur is not None and np.isfinite(self._sh):
            self._hist.append((self._sh, self._sl))
        self._cur = key
        self._sh, self._sl = -np.inf, np.inf
        self._b1h = self._b2h = -np.inf
        self._b1l = self._b2l = np.inf
        self._bias = 0
        self._decided = False
        self._pokes = {}                       # level key -> [dir, start bar, wick, closes beyond]
        self._done = set()                     # levels already used (trapped or accepted)
        self._setup = None
        self._order_bar = None
        self._trades_today = 0
        self._loss_today = False
        self._seen_closed = len(self.closed_trades)

    def _decide_bias(self):
        self._decided = True
        if not (np.isfinite(self._b1h) and np.isfinite(self._b2h)):
            return
        top, bot, hgt = self._b1h - self._b2h, self._b2l - self._b1l, self._b1h - self._b1l
        if hgt > 0 and abs(top - bot) >= self.middle_pct * hgt:
            self._bias = 1 if top > bot else -1

    def _levels(self, m):
        """Current named levels: list of (key, price)."""
        out = []
        if "prev" in self._use and self._hist:
            out += [("prev_h", self._hist[-1][0]), ("prev_l", self._hist[-1][1])]
        if "asia" in self._use and m >= self._b1:
            out += [("asia_h", self._b1h), ("asia_l", self._b1l)]
        if "box2" in self._use and m >= self._b2:
            out += [("box2_h", self._b2h), ("box2_l", self._b2l)]
        if "swing" in self._use:
            out += [(f"sw{b}", p) for b, p, _ in self._swings]
        return [(k, p) for k, p in out if np.isfinite(p)]

    def _opposing(self, side, entry, m):
        """Nearest level beyond entry in the trade's direction (None if none)."""
        lv = [p for _, p in self._levels(m)]
        if self._hist:
            lv += [max(h for h, _ in self._hist), min(l for _, l in self._hist)]
        ahead = [p for p in lv if (p - entry) * side > 0]
        return min(ahead, key=lambda p: abs(p - entry)) if ahead else None

    # ---- main loop ------------------------------------------------------------------------
    def next(self):
        i = self.i
        if self._sess[i] != self._cur:
            self._new_session(self._sess[i])
        m = self._min[i]
        H, L, C, O = self._H[i], self._L[i], self._C[i], self._O[i]

        # swings known at this bar; keep 3 days
        if i in self._ph:
            self._swings.append((i, self._ph[i], 1))
        if i in self._pl:
            self._swings.append((i, self._pl[i], -1))
        while self._swings and self._swings[0][0] < i - 864:
            self._swings.popleft()

        # boxes and session range
        self._sh, self._sl = max(self._sh, H), min(self._sl, L)
        if m < self._b1:
            self._b1h, self._b1l = max(self._b1h, H), min(self._b1l, L)
        elif m < self._b2:
            self._b2h, self._b2l = max(self._b2h, H), min(self._b2l, L)
        if not self._decided and m + 5 >= self._b2:
            self._decide_bias()

        # losses today on this pair
        if len(self.closed_trades) > self._seen_closed:
            if any(t.pl < 0 for t in self.closed_trades[self._seen_closed:]):
                self._loss_today = True
            self._seen_closed = len(self.closed_trades)

        self._manage(i, m)

        # pending limit: expire
        if self.orders and (m + 5 >= self._cut or (self._order_bar is not None and i - self._order_bar >= self.fill_bars)):
            self.cancel_orders()
        can_trade = (not self.trades and not self.orders and not self._loss_today
                     and self._trades_today < 2 and self._t0 <= m and m + 5 <= self._cut)
        self._track_traps(i, m, H, L, C, O, active=can_trade)
        if can_trade and self._setup is not None:
            self._try_entry(i, m)

    # ---- trap detection -------------------------------------------------------------------
    def _track_traps(self, i, m, H, L, C, O, active):
        prev_close = self._C[i - 1] if i else C
        for key, lv in self._levels(m):
            if key in self._done:
                continue
            p = self._pokes.get(key)
            if p is None:
                if H > lv and prev_close <= lv:
                    p = self._pokes[key] = [-1, i, H, 0]      # poke above -> possible short trap
                elif L < lv and prev_close >= lv:
                    p = self._pokes[key] = [1, i, L, 0]       # poke below -> possible long trap
                else:
                    continue
            else:
                p[2] = max(p[2], H) if p[0] < 0 else min(p[2], L)
            back = (C < lv) if p[0] < 0 else (C > lv)
            if back:
                fast = i - p[1] + 1 <= self.trap_bars
                strong = abs(C - O) >= self.reclaim_body_atr * self._atr[i]
                del self._pokes[key]
                self._done.add(key)
                if fast and strong and active:
                    # most recent trap wins (an opposite trap cancels the older one)
                    self._setup = dict(side=p[0], level=lv, wick=p[2], bar=i, key=key)
            else:
                p[3] += 1
                if p[3] >= self.trap_bars:                   # held beyond = acceptance
                    del self._pokes[key]
                    self._done.add(key)
                    if self._setup and self._setup["key"] == key:
                        self._setup = None

    # ---- entry ----------------------------------------------------------------------------
    def _try_entry(self, i, m):
        s = self._setup
        side, lv, wick = s["side"], s["level"], s["wick"]
        if i - s["bar"] > self.block_window:
            self._setup = None
            return
        spread = max(0.0, self._askC[i] - self._C[i])
        buf = self.stop_buffer_pips * self.pip
        if self.block == "none":
            if i != s["bar"]:
                self._setup = None
                return
            entry = self._C[i] if side < 0 else self._askC[i]
            limit = None
        else:
            n = self.block_bars
            if i - n + 1 <= s["bar"]:
                return                                       # block must form after the trap
            hi, lo = self._H[i - n + 1: i + 1].max(), self._L[i - n + 1: i + 1].min()
            if hi - lo > self.block_atr * self._atr[i]:
                return
            if (side < 0 and hi >= wick) or (side > 0 and lo <= wick):
                return
            entry = hi if side < 0 else lo + spread          # sell limit at block top / buy at block bottom (ask)
            limit = entry
        stop = wick + spread + buf if side < 0 else wick - buf
        R = abs(entry - stop)
        if R <= 0:
            return
        if self.block != "none" and abs(entry - lv) > R:    # block within ~1R of the reclaimed level
            return
        self._setup = None                                   # one decision per trap
        # filters
        if self.box2_bias != "off":
            if not self._bias or m < self._b2:
                return
            if (self.box2_bias == "with") != (side == self._bias):
                return
        tr = self._trend[i]
        if self.structure == "with" and tr != side:
            return
        if self.structure == "against" and tr != -side:
            return
        if self.edge_frac > 0 and self._hist:
            hi3 = max([h for h, _ in self._hist] + [self._sh])
            lo3 = min([l for _, l in self._hist] + [self._sl])
            pos = (entry - lo3) / (hi3 - lo3) if hi3 > lo3 else 0.5
            if (side < 0 and pos < 1 - self.edge_frac) or (side > 0 and pos > self.edge_frac):
                return
        opp = self._opposing(side, entry, m)
        if self.target == "level":
            if opp is None:
                tp_r = self.max_rr
            else:
                tp_r = (abs(opp - entry) - 1.5 * self.pip) / R
            if tp_r < self.min_space_rr:
                return
            tp_r = min(tp_r, self.max_rr)
        else:
            if opp is not None and abs(opp - entry) < self.min_space_rr * R:
                return
            tp_r = self.rr
        tp = entry + side * tp_r * R
        tag = s["key"].rstrip("0123456789") or "swing"
        if side > 0:
            self.buy(risk=self.risk, limit=limit, sl=stop, tp=tp, tag=f"Long trap {tag}")
        else:
            self.sell(risk=self.risk, limit=limit, sl=stop, tp=tp, tag=f"Short trap {tag}")
        self._order_bar = i
        self._trades_today += 1

    # ---- management -----------------------------------------------------------------------
    def _manage(self, i, m):
        for t in self.trades:
            if m + 5 >= self._close:
                t.close("Time exit")
                continue
            R = abs(t.entry_price - t.initial_sl)
            if R <= 0:
                continue
            best = (self._H[i] - t.entry_price) if t.is_long else (t.entry_price - self._L[i])
            held = i - t.entry_bar
            if self.manage == "2r" and not getattr(t, "_decided2r", False) and best >= 2 * R:
                t._decided2r = True
                if held <= self.momentum_bars:
                    t.sl = t.entry_price + (R if t.is_long else -R)     # lock +1R, keep target
                else:
                    t.close("2R no momentum")
                    continue
            if self.time_stop_bars and held >= self.time_stop_bars:
                now = (self._C[i] - t.entry_price) if t.is_long else (t.entry_price - self._askC[i])
                if now < R:
                    t.close("3h rule")
