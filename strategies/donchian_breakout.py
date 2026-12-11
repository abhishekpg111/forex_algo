import math

import numpy as np

from backtester import ATR, HIGHEST, LOWEST, Strategy


def prior_high(high, period):
    """Highest high of the previous `period` bars (excluding the current bar)."""
    return np.r_[np.nan, HIGHEST(high, period)[:-1]]


def prior_low(low, period):
    """Lowest low of the previous `period` bars (excluding the current bar)."""
    return np.r_[np.nan, LOWEST(low, period)[:-1]]


class DonchianBreakout(Strategy):
    """Trend following: buy a close above the previous N-bar high, sell a close below the previous N-bar low. ATR stop that trails behind price."""

    entry_period = 20  # breakout channel length
    atr_period = 14
    sl_atr = 2.0       # initial stop-loss distance in ATRs
    trail_atr = 3.0    # trailing stop distance in ATRs, measured from the close
    risk = 0.01        # fraction of equity lost if the initial stop is hit

    def init(self):
        n = self.entry_period
        self.upper = self.I(prior_high, self.data.High, n, name=f"Channel high {n}", overlay=True)
        self.lower = self.I(prior_low, self.data.Low, n, name=f"Channel low {n}", overlay=True)
        self.atr = self.I(ATR, self.data.High, self.data.Low, self.data.Close, self.atr_period,
                          name=f"ATR {self.atr_period}", plot=False)

    def next(self):
        close, atr = self.data.Close[-1], self.atr[-1]
        if math.isnan(atr) or math.isnan(self.upper[-1]):
            return
        # trail the stop of open trades; it only ever moves in the trade's favour
        for t in self.trades:
            if t.is_long:
                t.sl = max(t.sl, close - self.trail_atr * atr)
            else:
                t.sl = min(t.sl, close + self.trail_atr * atr)
        if self.position:
            return
        sl_pips = self.sl_atr * atr / self.pip
        if close > self.upper[-1]:
            self.buy(risk=self.risk, sl_pips=sl_pips)
        elif close < self.lower[-1]:
            self.sell(risk=self.risk, sl_pips=sl_pips)
