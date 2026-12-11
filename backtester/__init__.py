"""
A small forex backtesting engine with TradingView-style HTML reports.

    from backtester import run_backtest
    from strategies import MACross

    result = run_backtest(MACross, "EURUSD", "1h", start="2024-01-01", end="2025-01-01")
    print(result)
    result.save_report("report.html")
"""

from __future__ import annotations

from typing import Optional

from .engine import Backtest, Position, Strategy, Trade
from .forex import conversion_series, pip_size, split_pair
from .indicators import ATR, BOLLINGER, EMA, HIGHEST, LOWEST, RSI, SMA, crossover, crossunder
from .result import BacktestResult

__all__ = ["run_backtest", "Backtest", "Strategy", "Trade", "Position", "BacktestResult",
           "SMA", "EMA", "RSI", "ATR", "HIGHEST", "LOWEST", "BOLLINGER", "crossover", "crossunder",
           "pip_size"]


def run_backtest(strategy: type[Strategy], pair: str, interval: str = "1h",
                 period: Optional[str] = "1y", start=None, end=None,
                 params: Optional[dict] = None, cash: float = 10_000,
                 account_currency: str = "USD", leverage: float = 30,
                 commission_per_lot: float = 0.0, lot_step: float = 1000,
                 default_lots: float = 0.1, hedging: bool = False,
                 cache_dir: Optional[str] = "data", data=None) -> BacktestResult:
    """
    Download bid+ask candles from Dukascopy (cached in `cache_dir`) and backtest
    `strategy` on them. Pass `data` to use your own DataFrame instead.

    Returns a BacktestResult: .stats, .trades, .equity, .monthly, .save_report(path)
    """
    from forex_candles import fetch_candles

    if data is None:
        data = fetch_candles(pair, interval, period, start=start, end=end, price="both",
                             cache_dir=cache_dir)
    base, quote = split_pair(pair)
    acc = account_currency.upper()
    conversion = None
    if acc not in (base, quote):
        def fetch(sym):
            return fetch_candles(sym, interval, period, start=start, end=end, price="bid",
                                 cache_dir=cache_dir)
        conversion = conversion_series(pair, acc, data, fetch)
    bt = Backtest(data, strategy, pair, cash=cash, account_currency=acc, leverage=leverage,
                  commission_per_lot=commission_per_lot, lot_step=lot_step,
                  default_lots=default_lots, hedging=hedging, conversion=conversion,
                  interval=interval)
    return bt.run(params)
