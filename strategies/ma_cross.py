from backtester import EMA, Strategy, crossover, crossunder


class MACross(Strategy):
    """EMA crossover: long when the fast EMA crosses above the slow EMA, short when it crosses below. Always in the market."""

    fast = 20          # fast EMA length
    slow = 50          # slow EMA length
    lots = 0.1         # fixed size per trade (1 lot = 100,000 units)
    sl_pips = 0.0      # optional stop-loss in pips (0 = none, exit only on the opposite cross)

    def init(self):
        self.ema_fast = self.I(EMA, self.data.Close, self.fast, name=f"EMA {self.fast}")
        self.ema_slow = self.I(EMA, self.data.Close, self.slow, name=f"EMA {self.slow}")

    def next(self):
        sl = self.sl_pips or None
        if crossover(self.ema_fast, self.ema_slow) and not self.position.is_long:
            self.buy(lots=self.lots, sl_pips=sl)      # also closes any short first
        elif crossunder(self.ema_fast, self.ema_slow) and not self.position.is_short:
            self.sell(lots=self.lots, sl_pips=sl)     # also closes any long first
