"""
Common indicators. Each takes numpy arrays / pandas Series and returns a numpy
array of the same length (NaN where there isn't enough history yet).

Use them inside a strategy's init() through self.I(...), for example:
    self.ema = self.I(EMA, self.data.Close, 20)
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _s(x) -> pd.Series:
    return pd.Series(np.asarray(x, dtype=float))


def SMA(values, period: int) -> np.ndarray:
    """Simple moving average."""
    return _s(values).rolling(period, min_periods=period).mean().to_numpy()


def EMA(values, period: int) -> np.ndarray:
    """Exponential moving average (TradingView's ta.ema: seeded with an SMA)."""
    s = _s(values)
    out = np.full(len(s), np.nan)
    if len(s) < period:
        return out
    alpha = 2.0 / (period + 1)
    out[period - 1] = s.iloc[:period].mean()
    v = s.to_numpy()
    for i in range(period, len(s)):
        out[i] = alpha * v[i] + (1 - alpha) * out[i - 1]
    return out


def _rma(values: np.ndarray, period: int) -> np.ndarray:
    """Wilder's moving average (TradingView's ta.rma), seeded with an SMA."""
    out = np.full(len(values), np.nan)
    valid = np.where(~np.isnan(values))[0]
    if len(valid) < period:
        return out
    first = valid[0]
    out[first + period - 1] = np.mean(values[first:first + period])
    for i in range(first + period, len(values)):
        out[i] = (out[i - 1] * (period - 1) + values[i]) / period
    return out


def RSI(values, period: int = 14) -> np.ndarray:
    """Relative Strength Index (Wilder), 0-100."""
    v = np.asarray(values, dtype=float)
    delta = np.diff(v, prepend=np.nan)
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    gain[0] = loss[0] = np.nan
    avg_gain, avg_loss = _rma(gain, period), _rma(loss, period)
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = avg_gain / avg_loss
        rsi = 100 - 100 / (1 + rs)
    rsi[(avg_loss == 0) & ~np.isnan(avg_gain)] = 100.0
    return rsi


def ATR(high, low, close, period: int = 14) -> np.ndarray:
    """Average True Range (Wilder), in price units."""
    h, l, c = (np.asarray(x, dtype=float) for x in (high, low, close))
    prev_close = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - prev_close), np.abs(l - prev_close)]), axis=0)
    return _rma(tr, period)


def HIGHEST(values, period: int) -> np.ndarray:
    """Highest value of the last `period` bars, including the current one."""
    return _s(values).rolling(period, min_periods=period).max().to_numpy()


def LOWEST(values, period: int) -> np.ndarray:
    """Lowest value of the last `period` bars, including the current one."""
    return _s(values).rolling(period, min_periods=period).min().to_numpy()


def BOLLINGER(values, period: int = 20, mult: float = 2.0):
    """Bollinger Bands: returns (upper, middle, lower)."""
    s = _s(values)
    mid = s.rolling(period, min_periods=period).mean()
    sd = s.rolling(period, min_periods=period).std(ddof=0)
    return (mid + mult * sd).to_numpy(), mid.to_numpy(), (mid - mult * sd).to_numpy()


def crossover(a, b) -> bool:
    """True if `a` crossed above `b` on the current bar. `b` may be a number."""
    if len(a) < 2 or (not np.isscalar(b) and len(b) < 2):
        return False
    a1, a0 = a[-2], a[-1]
    b1, b0 = (b, b) if np.isscalar(b) else (b[-2], b[-1])
    if np.isnan([a1, a0, b1, b0]).any():
        return False
    return a1 <= b1 and a0 > b0


def crossunder(a, b) -> bool:
    """True if `a` crossed below `b` on the current bar. `b` may be a number."""
    if len(a) < 2 or (not np.isscalar(b) and len(b) < 2):
        return False
    a1, a0 = a[-2], a[-1]
    b1, b0 = (b, b) if np.isscalar(b) else (b[-2], b[-1])
    if np.isnan([a1, a0, b1, b0]).any():
        return False
    return a1 >= b1 and a0 < b0
