"""
Template for a new strategy. Copy this file to strategies/<your_name>.py (no leading
underscore) and it is picked up automatically by `python backtest.py --list`.

Rules of thumb
  * Compute indicators once in init() with self.I(...). Inside next(), index them like
    lists: x[-1] is the current (just closed) bar, x[-2] the one before.
  * next() runs after each bar closes; orders fill at the next bar's open.
  * Size trades with ONE of units=, lots= or risk= (risk needs sl or sl_pips).
  * Parameters are class attributes; override them per run with params={...} or
    --param name=value on the command line.
"""

import math

from backtester import ATR, EMA, RSI, SMA, Strategy, crossover, crossunder


class MyStrategy(Strategy):
    """One-line description shown in the report."""

    length = 50
    risk = 0.01
    sl_pips = 25.0
    tp_pips = 50.0

    def init(self):
        self.ma = self.I(SMA, self.data.Close, self.length, name=f"SMA {self.length}")

    def next(self):
        if self.position or math.isnan(self.ma[-1]):
            return
        if crossover(self.data.Close, self.ma):
            self.buy(risk=self.risk, sl_pips=self.sl_pips, tp_pips=self.tp_pips)
        elif crossunder(self.data.Close, self.ma):
            self.sell(risk=self.risk, sl_pips=self.sl_pips, tp_pips=self.tp_pips)
