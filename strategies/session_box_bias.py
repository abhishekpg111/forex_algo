import numpy as np
import pandas as pd

from backtester import Strategy

IST = "Asia/Kolkata"
# Limit-entry distance from the Box 2 stop, per pair, in MetaTrader points (10 points = 1 pip).
# Scaled from AUDUSD's 50 points by each pair's typical Box 2 height (Jun-Dec 2026).
SUGGESTED_POINTS = "EURUSD=50,GBPUSD=59,USDJPY=95,USDCHF=45,AUDUSD=50,USDCAD=46,NZDUSD=46"


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


class SessionBoxBias(Strategy):
    """Two IST session boxes (06:30-10:30 and 10:30-11:30): trade the Box 2 breakout toward the side of Box 1 with more room, stop at the other side of Box 2, target 1:3."""

    _timezone = IST          # show the report in IST

    # Times are IST (HH:MM) for the season named by `times_for`. In the other season every
    # time moves one hour, following the market's clocks (`dst_zone`):
    #   times_for="winter": in summer 06:30 -> 05:30, ..., 02:30 -> 01:30 IST
    #   times_for="summer": in winter 06:30 -> 07:30, ..., 02:30 -> 03:30 IST
    dst_zone = "Europe/London"   # "America/New_York" to follow US clocks, "" for fixed IST times
    times_for = "winter"
    box1_start = "06:30"
    box1_end = "10:30"
    box2_end = "11:30"
    entry_cutoff = "16:00"   # last 5-minute candle CLOSE that can trigger an entry
    exit_time = "02:30"      # close any open trade at this time (next morning)
    middle_pct = 0.20        # no trade if the two gaps differ by less than this share of Box 1's height
    rr = 3.0                 # target = rr x risk (1:3)
    sl_pips = 0.0            # fixed stop-loss in pips from entry; 0 = stop at the other side of Box 2
    entry_from_sl_pips = 0.0 # >0: limit entry this many pips inside the Box 2 stop (e.g. 5 = 50 points);
                             # 0: market entry on the breakout candle's close
    entry_points = ""        # per-pair limit distance in points, e.g. "AUDUSD=50,EURUSD=60"; a pair
                             # listed here overrides entry_from_sl_pips (see SUGGESTED_POINTS)
    confirm_candles = 1      # consecutive 5-minute closes beyond Box 2 needed to confirm the breakout
    wait_for_break = True    # limit entry only: place it after a candle closes beyond Box 2 (True)
                             # or straight after Box 2 completes (False)
    risk = 0.01              # 1% of equity lost if the stop is hit
    min_room_rr = 1.0        # entry needs room to the far Box 1 extreme (Box 1 top for buys, bottom
                             # for sells) of at least this many times the risk; 0 = off
    skip_if_box1_hit = True  # no trade if price reaches that Box 1 extreme before the entry triggers

    def init(self):
        idx = self.data.index.tz_convert(IST)       # full index during init (clock only, no prices)
        step = pd.Series(idx).diff().median()
        self._bar = int(step.total_seconds() // 60)
        start = _minutes(self.box1_start)
        rel = lambda hhmm: (_minutes(hhmm) - start) % 1440   # minutes after Box 1 opens
        self._b1_end, self._b2_end = rel(self.box1_end), rel(self.box2_end)
        self._cutoff, self._exit = rel(self.entry_cutoff), rel(self.exit_time)
        if not (0 < self._b1_end < self._b2_end < self._cutoff < self._exit):
            raise ValueError("Times must run box1_start < box1_end < box2_end < entry_cutoff < exit_time")

        # Session = the 24h starting at box1_start. For each bar: its session's start
        # time and how many minutes into the session the bar opens.
        # In summer the whole schedule runs an hour earlier in IST: add that hour to the
        # clock so 05:30 IST reads as 06:30.
        self._dst = np.zeros(len(idx), dtype="int64")
        if self.dst_zone:
            utc = idx.tz_convert("UTC").tz_localize(None)
            offset = (idx.tz_convert(self.dst_zone).tz_localize(None) - utc) // pd.Timedelta(minutes=1)
            standard = min(pd.Timestamp(f"2001-{m}-15", tz=self.dst_zone).utcoffset()
                           for m in (1, 7)) // pd.Timedelta(minutes=1)
            self._dst = np.asarray(offset - standard, dtype="int64")
            if self.times_for.lower() == "summer":
                self._dst -= 60
            elif self.times_for.lower() != "winter":
                raise ValueError('times_for must be "winter" or "summer"')
        shifted = idx + pd.to_timedelta(self._dst, unit="min") - pd.Timedelta(minutes=start)
        self._session = np.asarray(shifted.normalize().tz_localize(None).as_unit("ns").asi8)
        self._minute = np.asarray(shifted.hour * 60 + shifted.minute)
        self._cur = None
        self._offset_pips = self.entry_from_sl_pips
        for item in filter(None, (x.strip() for x in self.entry_points.split(","))):
            pair, _, pts = item.partition("=")
            if pair.strip().upper().replace("/", "") == self.pair:
                self._offset_pips = float(pts) / 10

    def _new_session(self, key):
        self._cur = key
        self._b1h = self._b2h = -np.inf
        self._b1l = self._b2l = np.inf
        self._bias = 0        # +1 bullish, -1 bearish, 0 none / not decided
        self._decided = False
        self._traded = False
        self._beyond = 0      # consecutive closes beyond Box 2 on the bias side
        self._invalid = False  # a filter cancelled today's trade

    def _decide(self):
        self._decided = True
        if not (np.isfinite(self._b1h) and np.isfinite(self._b2h)):
            return
        top_gap = self._b1h - self._b2h        # room from Box 2 top up to Box 1 top
        bottom_gap = self._b2l - self._b1l     # room from Box 2 bottom down to Box 1 bottom
        height = self._b1h - self._b1l
        if height <= 0 or abs(top_gap - bottom_gap) < self.middle_pct * height:
            label = "No trade (middle)"
        else:
            self._bias = 1 if top_gap > bottom_gap else -1
            label = "Bullish" if self._bias > 0 else "Bearish"
        # draw the boxes (times in IST)
        day = (pd.Timestamp(self._cur).tz_localize(IST)
               + pd.Timedelta(minutes=_minutes(self.box1_start) - int(self._dst[self.i])))
        b1_end = day + pd.Timedelta(minutes=self._b1_end)
        b2_end = day + pd.Timedelta(minutes=self._b2_end)
        self.add_box(day, b1_end, self._b1h, self._b1l, label=f"Box 1 · {day:%a %d %b}", color="#2962FF")
        self.add_box(b1_end, b2_end, self._b2h, self._b2l, label=f"Box 2 · {label}", color="#FF6D00",
                     extend_to=day + pd.Timedelta(minutes=self._cutoff))

    def _place_limit(self):
        """Limit entry `_offset_pips` inside Box 2's far side; stop at that side."""
        off = self._offset_pips * self.pip
        if self._bias > 0:
            self.buy(risk=self.risk, limit=self._b2l + off, sl=self._b2l, rr=self.rr, tag="Bullish")
        else:
            self.sell(risk=self.risk, limit=self._b2h - off, sl=self._b2h, rr=self.rr, tag="Bearish")
        self._traded = True

    def next(self):
        i = self.i
        if self._session[i] != self._cur:
            self._new_session(self._session[i])
        m = self._minute[i]                 # bar open, minutes into the session
        closes_at = m + self._bar           # bar close, minutes into the session
        high, low, close = self.data.High[-1], self.data.Low[-1], self.data.Close[-1]

        if m < self._b1_end:
            self._b1h, self._b1l = max(self._b1h, high), min(self._b1l, low)
        elif m < self._b2_end:
            self._b2h, self._b2l = max(self._b2h, high), min(self._b2l, low)

        if not self._decided and closes_at >= self._b2_end:
            self._decide()
            if self._bias and self._offset_pips and not self.wait_for_break:
                self._place_limit()
                return

        if self.orders and closes_at >= self._cutoff:
            self.cancel_orders()             # unfilled limit expires at the cut-off

        if self.position and closes_at >= self._exit:
            self.close("Time exit")          # time exit, fills at the next candle's open
            return

        if (self._bias and not self._traded and not self._invalid and not self.position
                and self._b2_end < closes_at <= self._cutoff):
            # price reached the far side of Box 1 before we got in -> no trade today
            if self.skip_if_box1_hit and ((self._bias > 0 and high >= self._b1h)
                                          or (self._bias < 0 and low <= self._b1l)):
                self._invalid = True
                return
            # a wrong-side break is ignored; we keep waiting for our side
            beyond = (self._bias > 0 and close > self._b2h) or (self._bias < 0 and close < self._b2l)
            self._beyond = self._beyond + 1 if beyond else 0   # a close back inside resets the count
            broke = self._beyond >= self.confirm_candles
            if self._offset_pips:
                if broke and self.wait_for_break:
                    self._place_limit()
                return
            fixed = self.sl_pips or None
            if not broke:
                return
            if self.min_room_rr > 0:
                stop = self._b2l if self._bias > 0 else self._b2h
                if fixed:
                    stop = close - self._bias * fixed * self.pip
                room = (self._b1h - close) if self._bias > 0 else (close - self._b1l)
                if room < self.min_room_rr * abs(close - stop):
                    self._invalid = True       # not enough room to Box 1's far side
                    return
            if self._bias > 0 and close > self._b2h:
                self.buy(risk=self.risk, sl=None if fixed else self._b2l, sl_pips=fixed,
                         rr=self.rr, tag="Bullish")
                self._traded = True
            elif self._bias < 0 and close < self._b2l:
                self.sell(risk=self.risk, sl=None if fixed else self._b2h, sl_pips=fixed,
                          rr=self.rr, tag="Bearish")
                self._traded = True
