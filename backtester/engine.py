"""
A bar-by-bar forex backtesting engine.

How a bar is processed (bar i):
  1. Orders placed during bar i-1 fill at bar i's open: buys at the ASK open,
     sells at the BID open. Closing a long sells at the bid; closing a short buys
     at the ask. So the real spread of every candle is paid.
  2. Stop-loss / take-profit are checked against bar i's range (longs against bid
     prices, shorts against ask prices). If the bar opens beyond a level, the trade
     fills at the open (gap). If both levels are inside one bar, the stop-loss is
     assumed to have been hit first (the conservative choice).
     Limit orders fill when the bar trades through the limit price (a gap past it
     fills at the open). On the bar a limit fills, only the stop-loss is checked,
     because the candle may have reached the target before the fill.
     Limit orders fill when the bar trades through the limit price (a gap past it
     fills at the open). On the bar a limit fills, only the stop-loss is checked,
     because the candle may have reached the target before the fill.
  3. Trailing stops move using bar i's high/low; the new level applies from bar i+1.
  4. Equity is marked to bar i's close and recorded.
  5. strategy.next() runs, seeing data up to and including bar i only.
Open trades are closed at the last bar's close when the data ends.

Not modelled: overnight swap/rollover fees, slippage beyond the candle's spread,
partial fills.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import numpy as np
import pandas as pd

from .forex import STANDARD_LOT, pip_size, price_decimals, split_pair


# --------------------------------------------------------------------------- #
# Views onto data that only reveal bars up to the current one
# --------------------------------------------------------------------------- #

class _View:
    """An array that only shows values up to the current bar (no look-ahead).

    Index it like a list: view[-1] is the current bar, view[-2] the previous one.
    """
    __slots__ = ("_arr", "_bt", "name")

    def __init__(self, arr: np.ndarray, bt: "Backtest", name: str = ""):
        self._arr, self._bt, self.name = arr, bt, name

    @property
    def values(self) -> np.ndarray:
        return self._arr[: self._bt._i + 1]

    def __getitem__(self, key):
        return self.values[key]

    def __len__(self) -> int:
        return self._bt._i + 1

    def __array__(self, dtype=None, copy=None):
        v = self.values
        return v.astype(dtype) if dtype is not None else v

    def __float__(self) -> float:
        return float(self.values[-1])

    def __repr__(self) -> str:
        return f"<{self.name or 'series'} last={self.values[-1]!r} len={len(self)}>"


class _Data:
    """Price data as seen by the strategy: bid OHLC, volume, ask OHLC and time."""

    def __init__(self, df: pd.DataFrame, bt: "Backtest"):
        self._bt = bt
        self._index = df.index
        for col in ("Open", "High", "Low", "Close", "Volume",
                    "AskOpen", "AskHigh", "AskLow", "AskClose"):
            if col in df.columns:
                setattr(self, col, _View(df[col].to_numpy(dtype=float), bt, col))

    @property
    def index(self) -> pd.DatetimeIndex:
        return self._index[: self._bt._i + 1]

    @property
    def time(self) -> pd.Timestamp:
        """Timestamp of the current bar."""
        return self._index[self._bt._i]

    def __len__(self) -> int:
        return self._bt._i + 1


# --------------------------------------------------------------------------- #
# Orders, trades, position
# --------------------------------------------------------------------------- #

@dataclass
class _Order:
    side: int                     # +1 buy, -1 sell
    units: Optional[float] = None
    risk: Optional[float] = None
    sl: Optional[float] = None
    tp: Optional[float] = None
    sl_pips: Optional[float] = None
    tp_pips: Optional[float] = None
    trail_pips: Optional[float] = None
    tag: Optional[str] = None
    rr: Optional[float] = None    # take-profit at rr x the stop distance
    limit: Optional[float] = None  # limit price; None = market order


@dataclass
class Trade:
    """One trade. While it is open you may change `sl` and `tp` from a strategy."""
    id: int
    side: int
    units: float
    entry_bar: int
    entry_time: pd.Timestamp
    entry_price: float
    sl: Optional[float] = None
    tp: Optional[float] = None
    trail_pips: Optional[float] = None
    tag: Optional[str] = None
    initial_sl: Optional[float] = None
    entry_commission: float = 0.0
    exit_bar: Optional[int] = None
    exit_time: Optional[pd.Timestamp] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None
    exit_commission: float = 0.0
    pl: Optional[float] = None    # net profit in account currency (after commission)
    _bt: Any = field(default=None, repr=False)
    _close_requested: bool = field(default=False, repr=False)
    _close_reason: str = field(default="Signal", repr=False)
    _trailed: bool = field(default=False, repr=False)
    _limit_fill_bar: Optional[int] = field(default=None, repr=False)

    @property
    def is_long(self) -> bool:
        return self.side > 0

    @property
    def is_short(self) -> bool:
        return self.side < 0

    @property
    def is_open(self) -> bool:
        return self.exit_bar is None

    @property
    def lots(self) -> float:
        return self.units / STANDARD_LOT

    @property
    def pl_pips(self) -> float:
        """Current (open) or final (closed) result in pips."""
        if not self.is_open:
            return self.side * (self.exit_price - self.entry_price) / self._bt.pip
        return self.side * (self._bt._exit_price_now(self.side) - self.entry_price) / self._bt.pip

    def close(self, reason: str = "Signal") -> None:
        """Close this trade at the next bar's open. `reason` appears in the trade list."""
        self._close_requested = True
        self._close_reason = reason


class Position:
    """The net position: the sum of all open trades."""

    def __init__(self, bt: "Backtest"):
        self._bt = bt

    @property
    def units(self) -> float:
        """Signed units: positive long, negative short, 0 flat."""
        return sum(t.side * t.units for t in self._bt.open_trades)

    @property
    def lots(self) -> float:
        return self.units / STANDARD_LOT

    @property
    def is_long(self) -> bool:
        return self.units > 0

    @property
    def is_short(self) -> bool:
        return self.units < 0

    @property
    def pl(self) -> float:
        """Unrealised profit of open trades in account currency (before exit commission)."""
        return self._bt._unrealised()

    def close(self, reason: str = "Signal") -> None:
        """Close every open trade at the next bar's open."""
        for t in self._bt.open_trades:
            t.close(reason)

    def __bool__(self) -> bool:
        return bool(self._bt.open_trades)

    def __repr__(self) -> str:
        return f"<Position units={self.units:+,.0f} pl={self.pl:,.2f}>"


# --------------------------------------------------------------------------- #
# Strategy base class
# --------------------------------------------------------------------------- #

@dataclass
class _Box:
    start: pd.Timestamp
    end: pd.Timestamp
    top: float
    bottom: float
    label: Optional[str]
    color: Optional[str]
    extend_to: Optional[pd.Timestamp]


@dataclass
class _IndicatorInfo:
    name: str
    values: np.ndarray
    overlay: bool
    color: Optional[str]


def _coerce(value, default):
    """Convert a parameter value (possibly text from the command line) to the default's type."""
    if isinstance(default, bool):
        if isinstance(value, str):
            low = value.strip().lower()
            if low in ("true", "1", "yes", "on"):
                return True
            if low in ("false", "0", "no", "off"):
                return False
            raise ValueError(f"Expected true/false, got '{value}'")
        return bool(value)
    if isinstance(default, int) and isinstance(value, str):
        f = float(value)
        return int(f) if f.is_integer() else f
    if isinstance(default, (int, float)) and not isinstance(value, bool):
        return type(default)(value) if not (isinstance(default, int) and isinstance(value, float)
                                            and not value.is_integer()) else value
    return value


class Strategy:
    """
    Base class for strategies. Subclass it and implement init() and next().

    Parameters are plain class attributes (numbers, booleans or text). They can be
    overridden per run, e.g. run_backtest(MyStrategy, ..., params={"fast": 10}).

        class MyStrategy(Strategy):
            fast = 20
            slow = 50

            def init(self):
                self.ema_fast = self.I(EMA, self.data.Close, self.fast)
                self.ema_slow = self.I(EMA, self.data.Close, self.slow)

            def next(self):
                if crossover(self.ema_fast, self.ema_slow):
                    self.buy(risk=0.01, sl_pips=30, tp_pips=60)

    Available inside the strategy:
      self.data      bid Open/High/Low/Close/Volume and AskOpen/.../AskClose, index, time
      self.I(...)    register an indicator (computed once, shown in the report)
      self.buy(...) / self.sell(...)   market orders, filled at the next bar's open
      self.position  net position (units, is_long, is_short, pl, close())
      self.trades    open trades (each has sl, tp, close())
      self.closed_trades, self.equity, self.balance, self.pip, self.pair, self.i
    """

    _timezone: Optional[str] = None   # default timezone for reports, e.g. "Asia/Kolkata"

    def __init__(self, bt: "Backtest", params: dict):
        self._bt = bt
        self._indicators: list[_IndicatorInfo] = []
        self._boxes: list[_Box] = []
        allowed = self.get_params()
        for k, v in params.items():
            if k not in allowed:
                raise ValueError(f"{type(self).__name__} has no parameter '{k}'. "
                                 f"Parameters: {list(allowed)}")
            setattr(self, k, _coerce(v, allowed[k]))

    # ----- parameters -----------------------------------------------------
    @classmethod
    def get_params(cls) -> dict:
        """The strategy's parameters and their default values."""
        out: dict = {}
        for klass in reversed(cls.__mro__):
            if klass in (Strategy, object):
                continue
            for k, v in vars(klass).items():
                if not k.startswith("_") and isinstance(v, (bool, int, float, str)):
                    out[k] = v
        return out

    def current_params(self) -> dict:
        return {k: getattr(self, k) for k in self.get_params()}

    # ----- to implement -----------------------------------------------------
    def init(self) -> None:
        """Set up indicators. Runs once before the first bar."""

    def next(self) -> None:
        """Decide what to do. Runs after every bar closes."""
        raise NotImplementedError

    # ----- helpers ------------------------------------------------------------
    def I(self, func: Callable, *args, name: Optional[str] = None,
          overlay: Optional[bool] = None, color: Optional[str] = None,
          plot: bool = True, **kwargs):
        """
        Compute an indicator over the whole data set once and return a view of it
        that only reveals values up to the current bar.

        name     label in the report (default: function name and arguments)
        overlay  draw on the price chart (True) or in a separate pane (False);
                 guessed from the values when not given
        plot     False to keep it out of the report
        Functions returning several arrays (e.g. BOLLINGER) give a tuple of views.
        """
        conv = [a._arr if isinstance(a, _View) else a for a in args]
        result = func(*conv, **kwargs)
        arrays = list(result) if isinstance(result, tuple) else [result]
        n = len(self._bt.df)
        if name is None:
            arg_txt = ", ".join(str(a) for a in args if not isinstance(a, (_View, np.ndarray, pd.Series)))
            name = f"{func.__name__}({arg_txt})" if arg_txt else func.__name__
        names = [name] if len(arrays) == 1 else [f"{name} [{k}]" for k in range(len(arrays))]
        views = []
        for nm, arr in zip(names, arrays):
            arr = np.asarray(arr, dtype=float)
            if arr.shape != (n,):
                raise ValueError(f"Indicator '{nm}' returned shape {arr.shape}, expected ({n},)")
            if plot:
                ov = overlay if overlay is not None else self._looks_like_price(arr)
                self._indicators.append(_IndicatorInfo(nm, arr, ov, color))
            views.append(_View(arr, self._bt, nm))
        return tuple(views) if len(views) > 1 else views[0]

    def _looks_like_price(self, arr: np.ndarray) -> bool:
        close = self._bt.df["Close"].to_numpy()
        v = arr[~np.isnan(arr)]
        if len(v) == 0:
            return False
        lo, hi = np.nanmin(close), np.nanmax(close)
        span = hi - lo
        return bool(np.nanmin(v) > lo - span and np.nanmax(v) < hi + span)

    def buy(self, units: Optional[float] = None, lots: Optional[float] = None,
            risk: Optional[float] = None, sl: Optional[float] = None,
            tp: Optional[float] = None, sl_pips: Optional[float] = None,
            tp_pips: Optional[float] = None, trail_pips: Optional[float] = None,
            rr: Optional[float] = None, limit: Optional[float] = None,
            tag: Optional[str] = None) -> None:
        """
        Market buy at the next bar's open (ask price).

        Size with ONE of: units, lots (1 lot = 100,000 units) or risk (fraction of
        equity lost if the stop-loss is hit, e.g. 0.01 = 1%; needs sl or sl_pips).
        With none, the backtest's default_lots is used.
        Stops: sl/tp as prices, or sl_pips/tp_pips measured from the fill price.
        rr: take-profit at rr times the stop distance from the fill price (rr=3 is 1:3).
        limit: place a limit order at this price instead of a market order. It stays
        pending until filled or cancelled with cancel_orders(). A buy limit fills when
        the ask trades at or below it, a sell limit when the bid trades at or above it.
        trail_pips: trailing stop distance in pips.
        """
        self._bt._queue(_Order(+1, *self._size(units, lots, risk), sl, tp, sl_pips, tp_pips, trail_pips, tag, rr, limit))

    def sell(self, units: Optional[float] = None, lots: Optional[float] = None,
             risk: Optional[float] = None, sl: Optional[float] = None,
             tp: Optional[float] = None, sl_pips: Optional[float] = None,
             tp_pips: Optional[float] = None, trail_pips: Optional[float] = None,
             rr: Optional[float] = None, limit: Optional[float] = None,
            tag: Optional[str] = None) -> None:
        """Market sell at the next bar's open (bid price). Same options as buy()."""
        self._bt._queue(_Order(-1, *self._size(units, lots, risk), sl, tp, sl_pips, tp_pips, trail_pips, tag, rr, limit))

    def _size(self, units, lots, risk=None):
        given = sum(x is not None for x in (units, lots, risk))
        if given > 1:
            raise ValueError("Give only one of units, lots or risk")
        if lots is not None:
            units = lots * STANDARD_LOT
        return units, risk

    def close(self, reason: str = "Signal") -> None:
        """Close every open trade at the next bar's open. `reason` appears in the trade list."""
        self.position.close(reason)

    @property
    def orders(self) -> list:
        """Pending limit orders."""
        return list(self._bt._limits)

    def cancel_orders(self) -> None:
        """Cancel all pending orders (limit orders and not-yet-filled market orders)."""
        self._bt._limits.clear()
        self._bt._pending.clear()

    def add_box(self, start, end, top: float, bottom: float, label: Optional[str] = None,
                color: Optional[str] = None, extend_to=None) -> None:
        """
        Draw a shaded box on the report's price chart from `start` to `end` (times)
        between `top` and `bottom`. `extend_to` continues its top and bottom as dashed
        lines up to that time. `color` is a hex colour like "#2962FF".
        """
        self._boxes.append(_Box(pd.Timestamp(start), pd.Timestamp(end), float(top), float(bottom),
                                label, color, pd.Timestamp(extend_to) if extend_to is not None else None))

    # ----- state ----------------------------------------------------------------
    @property
    def data(self) -> _Data:
        return self._bt._data

    @property
    def position(self) -> Position:
        return self._bt._position

    @property
    def trades(self) -> list[Trade]:
        return list(self._bt.open_trades)

    @property
    def closed_trades(self) -> list[Trade]:
        return list(self._bt.closed_trades)

    @property
    def equity(self) -> float:
        return self._bt._equity_now

    @property
    def balance(self) -> float:
        return self._bt.balance

    @property
    def pip(self) -> float:
        return self._bt.pip

    @property
    def pair(self) -> str:
        return self._bt.pair

    @property
    def i(self) -> int:
        """Index of the current bar (0-based)."""
        return self._bt._i


# --------------------------------------------------------------------------- #
# The engine
# --------------------------------------------------------------------------- #

class Backtest:
    """
    Run a Strategy over a DataFrame of candles.

    data must have bid columns Open/High/Low/Close (and optionally Volume) and
    should have AskOpen/AskHigh/AskLow/AskClose. Without ask columns, a fixed
    `spread_pips` is added to bid prices to make them.

    cash                 starting balance in account currency
    account_currency     e.g. "USD"
    leverage             e.g. 30 means 1/30 of the trade's value is held as margin
    commission_per_lot   charged per side per standard lot, in account currency
    lot_step             trade sizes are rounded down to this many units (1000 = micro lot)
    default_lots         size used when an order gives no size
    hedging              False: an opposite order first closes open trades
    conversion           array turning quote-currency amounts into account currency
                         (see forex.conversion_series); required unless the pair's
                         quote or base currency is the account currency
    """

    def __init__(self, data: pd.DataFrame, strategy: type[Strategy], pair: str, *,
                 cash: float = 10_000, account_currency: str = "USD",
                 leverage: float = 30, commission_per_lot: float = 0.0,
                 spread_pips: Optional[float] = None, lot_step: float = 1000,
                 default_lots: float = 0.1, hedging: bool = False,
                 conversion: Optional[np.ndarray] = None, interval: Optional[str] = None):
        if not isinstance(data.index, pd.DatetimeIndex):
            raise TypeError("data must have a DatetimeIndex")
        missing = {"Open", "High", "Low", "Close"} - set(data.columns)
        if missing:
            raise ValueError(f"data is missing columns: {sorted(missing)}")
        df = data.copy()
        df = df[~df.index.duplicated(keep="last")].sort_index()
        df = df.dropna(subset=["Open", "High", "Low", "Close"])
        if "Volume" not in df.columns:
            df["Volume"] = 0.0
        self.pair = pair.upper().replace("/", "")
        self.pip = pip_size(self.pair)
        self.decimals = price_decimals(self.pair)
        if not {"AskOpen", "AskHigh", "AskLow", "AskClose"} <= set(df.columns):
            if spread_pips is None:
                raise ValueError("data has no ask prices: add Ask columns (fetch with "
                                 "price='both') or pass spread_pips")
            for c in ("Open", "High", "Low", "Close"):
                df["Ask" + c] = df[c] + spread_pips * self.pip
        self.df = df
        self.strategy_cls = strategy
        self.interval = interval or data.attrs.get("interval")
        self.settings = dict(cash=cash, account_currency=account_currency.upper(),
                             leverage=leverage, commission_per_lot=commission_per_lot,
                             lot_step=lot_step, default_lots=default_lots, hedging=hedging,
                             spread_pips=spread_pips)
        base, quote = split_pair(self.pair)
        acc = account_currency.upper()
        if conversion is None:
            if quote == acc:
                conversion = np.ones(len(df))
            elif base == acc:
                conversion = 1.0 / df["Close"].to_numpy()
            else:
                raise ValueError(f"Pass `conversion` to turn {quote} into {acc} "
                                 "(run_backtest does this for you).")
        self.conv = np.asarray(conversion, dtype=float)
        if len(self.conv) != len(df):
            raise ValueError("conversion must have one value per bar")

    # ------------------------------------------------------------------ #
    def run(self, params: Optional[dict] = None):
        from .result import BacktestResult

        df, n = self.df, len(self.df)
        if n < 2:
            raise ValueError("Need at least 2 bars to backtest")
        self._o, self._h, self._l, self._c = (df[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close"))
        self._ao, self._ah, self._al, self._ac = (df[k].to_numpy(dtype=float) for k in ("AskOpen", "AskHigh", "AskLow", "AskClose"))
        self._times = df.index
        s = self.settings
        self.balance = float(s["cash"])
        self.open_trades: list[Trade] = []
        self.closed_trades: list[Trade] = []
        self.rejected: list[dict] = []
        self._pending: list[_Order] = []
        self._limits: list[_Order] = []
        self._next_id = 1
        self._i = n - 1  # init() sees the full arrays to compute indicators
        self._data = _Data(df, self)
        self._position = Position(self)
        self._equity_now = self.balance

        strat = self.strategy_cls(self, params or {})
        strat.init()

        equity = np.empty(n)
        balance = np.empty(n)
        stopped_out = False
        for i in range(n):
            self._i = i
            if i > 0 and not stopped_out:
                self._process_orders(i)
                self._check_exits(i)
                self._trail(i)
            self._equity_now = self.balance + self._unrealised()
            if not stopped_out and self.open_trades and self._equity_now <= 0:
                for t in list(self.open_trades):
                    self._exit(t, i, self._exit_price_now(t.side, close=True), "Stop out")
                self._equity_now = self.balance
                stopped_out = True
            equity[i], balance[i] = self._equity_now, self.balance
            if not stopped_out:
                strat.next()

        # close anything still open at the final close
        for t in list(self.open_trades):
            self._exit(t, n - 1, self._exit_price_now(t.side, close=True), "End of data")
        equity[-1] = balance[-1] = self.balance
        self._pending.clear()
        self._limits.clear()

        return BacktestResult(self, strat, equity, balance)

    # ------------------------------------------------------------------ #
    def _queue(self, order: _Order) -> None:
        self._pending.append(order)

    def _exit_price_now(self, side: int, close: bool = True) -> float:
        """Price a trade would exit at on the current bar's close."""
        i = self._i
        return self._c[i] if side > 0 else self._ac[i]

    def _unrealised(self) -> float:
        i = self._i
        total = 0.0
        for t in self.open_trades:
            px = self._c[i] if t.side > 0 else self._ac[i]
            total += t.side * t.units * (px - t.entry_price) * self.conv[i]
        return total

    def _used_margin(self, i: int) -> float:
        lev = self.settings["leverage"]
        return sum(t.units * self._c[i] * self.conv[i] / lev for t in self.open_trades)

    def _commission(self, units: float) -> float:
        return self.settings["commission_per_lot"] * units / STANDARD_LOT

    def _process_orders(self, i: int) -> None:
        # 1) explicit closes
        for t in [t for t in self.open_trades if t._close_requested]:
            self._exit(t, i, self._o[i] if t.side > 0 else self._ao[i], t._close_reason)
        orders, self._pending = self._pending, []
        for od in orders:
            if od.limit is not None:
                # like a trading platform: a buy limit must sit below the market and a
                # sell limit above it (checked against the close when it was placed)
                if od.side > 0 and od.limit >= self._ac[i - 1]:
                    self._reject(i, od, "buy limit at or above the market price")
                elif od.side < 0 and od.limit <= self._c[i - 1]:
                    self._reject(i, od, "sell limit at or below the market price")
                else:
                    self._limits.append(od)   # becomes active from this bar
                continue
            self._reverse_if_needed(od, i)
            self._open(od, i)
        # 3) limit orders: fill if this bar trades through the limit price
        for od in list(self._limits):
            if od.side > 0 and self._al[i] <= od.limit:
                fill = min(self._ao[i], od.limit)      # gap below the limit fills at the open
            elif od.side < 0 and self._h[i] >= od.limit:
                fill = max(self._o[i], od.limit)
            else:
                continue
            self._limits.remove(od)
            self._reverse_if_needed(od, i)
            at_open = fill == (self._ao[i] if od.side > 0 else self._o[i])
            self._open(od, i, entry=fill, limit_fill=not at_open)

    def _reverse_if_needed(self, od: _Order, i: int) -> None:
        # without hedging, an opposite order closes open opposite trades first
        if not self.settings["hedging"]:
            for t in [t for t in self.open_trades if t.side == -od.side]:
                self._exit(t, i, self._o[i] if t.side > 0 else self._ao[i], "Reversed")

    def _reject(self, i: int, od: _Order, reason: str) -> None:
        self.rejected.append(dict(time=self._times[i], side="buy" if od.side > 0 else "sell",
                                  reason=reason))

    def _open(self, od: _Order, i: int, entry: Optional[float] = None,
              limit_fill: bool = False) -> None:
        if entry is None:
            entry = self._ao[i] if od.side > 0 else self._o[i]
        pip = self.pip
        sl = od.sl if od.sl is not None else (
            entry - od.side * od.sl_pips * pip if od.sl_pips is not None else None)
        tp = od.tp if od.tp is not None else (
            entry + od.side * od.tp_pips * pip if od.tp_pips is not None else None)
        if od.rr is not None and tp is None:
            if sl is None:
                return self._reject(i, od, "rr target needs a stop-loss")
            tp = entry + od.side * od.rr * abs(entry - sl)
        if sl is not None and (sl - entry) * od.side >= 0:
            return self._reject(i, od, f"stop-loss {sl:.{self.decimals}f} is on the wrong side of entry {entry:.{self.decimals}f}")
        if tp is not None and (tp - entry) * od.side <= 0:
            return self._reject(i, od, f"take-profit {tp:.{self.decimals}f} is on the wrong side of entry {entry:.{self.decimals}f}")

        equity = self.balance + self._unrealised()
        step = self.settings["lot_step"]
        if od.risk is not None:
            if sl is None:
                return self._reject(i, od, "risk sizing needs a stop-loss")
            per_unit = abs(entry - sl) * self.conv[i] + 2 * self._commission(1)
            units = equity * od.risk / per_unit
        elif od.units is not None:
            units = od.units
        else:
            units = self.settings["default_lots"] * STANDARD_LOT
        units = math.floor(units / step + 1e-9) * step
        if units <= 0:
            return self._reject(i, od, "size rounds down to zero")

        lev = self.settings["leverage"]
        needed = units * entry * self.conv[i] / lev
        if self._used_margin(i) + needed > equity:
            return self._reject(i, od, "not enough margin")

        comm = self._commission(units)
        self.balance -= comm
        t = Trade(id=self._next_id, side=od.side, units=units, entry_bar=i,
                  entry_time=self._times[i], entry_price=entry, sl=sl, tp=tp,
                  trail_pips=od.trail_pips, tag=od.tag, initial_sl=sl,
                  entry_commission=comm, _bt=self,
                  _limit_fill_bar=i if limit_fill else None)
        self._next_id += 1
        self.open_trades.append(t)

    def _check_exits(self, i: int) -> None:
        for t in list(self.open_trades):
            if t.side > 0:
                o, hi, lo = self._o[i], self._h[i], self._l[i]
                sl_hit = t.sl is not None and lo <= t.sl
                tp_hit = t.tp is not None and hi >= t.tp and t._limit_fill_bar != i
                if tp_hit and o >= t.tp:
                    self._exit(t, i, o, "Take profit")
                elif sl_hit:
                    self._exit(t, i, o if o <= t.sl else t.sl,
                               self._stop_reason(t))
                elif tp_hit:
                    self._exit(t, i, t.tp, "Take profit")
            else:
                o, hi, lo = self._ao[i], self._ah[i], self._al[i]
                sl_hit = t.sl is not None and hi >= t.sl
                tp_hit = t.tp is not None and lo <= t.tp and t._limit_fill_bar != i
                if tp_hit and o <= t.tp:
                    self._exit(t, i, o, "Take profit")
                elif sl_hit:
                    self._exit(t, i, o if o >= t.sl else t.sl,
                               self._stop_reason(t))
                elif tp_hit:
                    self._exit(t, i, t.tp, "Take profit")

    @staticmethod
    def _stop_reason(t: Trade) -> str:
        moved = t._trailed or (t.initial_sl is not None and t.sl != t.initial_sl)
        return "Trailing stop" if moved else "Stop loss"

    def _trail(self, i: int) -> None:
        for t in self.open_trades:
            if not t.trail_pips:
                continue
            d = t.trail_pips * self.pip
            if t.side > 0:
                new = self._h[i] - d
                if t.sl is None or new > t.sl:
                    t.sl, t._trailed = new, True
            else:
                new = self._al[i] + d
                if t.sl is None or new < t.sl:
                    t.sl, t._trailed = new, True

    def _exit(self, t: Trade, i: int, price: float, reason: str) -> None:
        gross = t.side * t.units * (price - t.entry_price) * self.conv[i]
        comm = self._commission(t.units)
        self.balance += gross - comm
        t.exit_bar, t.exit_time, t.exit_price, t.exit_reason = i, self._times[i], price, reason
        t.exit_commission = comm
        t.pl = gross - comm - t.entry_commission
        self.open_trades.remove(t)
        self.closed_trades.append(t)
