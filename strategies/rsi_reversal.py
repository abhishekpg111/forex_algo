import math

from backtester import ATR, RSI, Strategy, crossover, crossunder


class RSIReversal(Strategy):
    """Mean reversion: buy when RSI climbs back above oversold, sell when it falls back below overbought. ATR stop and target, risking a fixed share of equity per trade."""

    rsi_period = 14
    oversold = 30.0
    overbought = 70.0
    atr_period = 14
    sl_atr = 1.5       # stop-loss distance in ATRs
    tp_atr = 2.0       # take-profit distance in ATRs
    risk = 0.01        # fraction of equity lost if the stop is hit (0.01 = 1%)

    def init(self):
        self.rsi = self.I(RSI, self.data.Close, self.rsi_period, name=f"RSI {self.rsi_period}")
        self.atr = self.I(ATR, self.data.High, self.data.Low, self.data.Close, self.atr_period,
                          name=f"ATR {self.atr_period}", plot=False)

    def next(self):
        if self.position:
            return  # one trade at a time; exits come from the stop or target
        atr = self.atr[-1]
        if math.isnan(atr):
            return
        sl_pips, tp_pips = self.sl_atr * atr / self.pip, self.tp_atr * atr / self.pip
        if crossover(self.rsi, self.oversold):
            self.buy(risk=self.risk, sl_pips=sl_pips, tp_pips=tp_pips)
        elif crossunder(self.rsi, self.overbought):
            self.sell(risk=self.risk, sl_pips=sl_pips, tp_pips=tp_pips)
