"""The outcome of a backtest: statistics, trades, equity curve and the report."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from .metrics import FORMATS, SECTIONS, compute_stats, drawdown, format_value, monthly_returns

if TYPE_CHECKING:
    from .engine import Backtest, Strategy


class BacktestResult:
    """
    Attributes
      stats     dict of statistics (see metrics.SECTIONS for the list)
      trades    DataFrame, one row per closed trade
      equity    DataFrame with Equity, Balance, Drawdown, DrawdownPct per bar
      monthly   DataFrame of monthly returns in % (rows years, columns months)
      rejected  DataFrame of orders the engine refused, with the reason
      params    the strategy parameters used
      settings  the account and cost settings used
    """

    def __init__(self, bt: "Backtest", strategy: "Strategy", equity: np.ndarray,
                 balance: np.ndarray):
        self.pair = bt.pair
        self.interval = bt.interval
        self.data = bt.df
        self.decimals = bt.decimals
        self.pip = bt.pip
        self.strategy_name = type(strategy).__name__
        self.strategy_doc = (type(strategy).__doc__ or "").strip()
        self.params = strategy.current_params()
        self.settings = dict(bt.settings)
        self.indicators = strategy._indicators
        self.boxes = strategy._boxes
        self.timezone = type(strategy)._timezone or "UTC"
        self.currency = self.settings["account_currency"]
        spread = (bt.df["AskClose"] - bt.df["Close"]) / bt.pip
        self.settings["median_spread_pips"] = float(spread.median())

        eq = pd.Series(equity, index=bt.df.index, name="Equity")
        self.equity = pd.concat([eq, pd.Series(balance, index=bt.df.index, name="Balance"),
                                 drawdown(eq)], axis=1)
        self.trades = self._trades_frame(bt.closed_trades, bt.pip, bt.conv)
        self.rejected = pd.DataFrame(bt.rejected, columns=["time", "side", "reason"])
        initial = self.settings["cash"]
        self.stats = compute_stats(eq, self.trades, bt.df, initial, len(bt.rejected))
        self.monthly = monthly_returns(eq, initial)

    @staticmethod
    def _trades_frame(trades, pip: float, conv) -> pd.DataFrame:
        rows = []
        for t in sorted(trades, key=lambda t: (t.entry_bar, t.id)):
            # R = net profit / money at risk at entry (stop distance x size, in account currency)
            risk = (abs(t.entry_price - t.initial_sl) * t.units * conv[t.entry_bar]
                    if t.initial_sl is not None else math.nan)
            move = t.side * (t.exit_price - t.entry_price)
            rows.append({
                "ID": t.id, "Side": "Long" if t.side > 0 else "Short",
                "Lots": t.units / 100_000, "Units": t.units,
                "EntryTime": t.entry_time, "EntryPrice": t.entry_price,
                "ExitTime": t.exit_time, "ExitPrice": t.exit_price,
                "SL": t.initial_sl, "TP": t.tp, "ExitReason": t.exit_reason,
                "Pips": move / pip, "PnL": t.pl,
                "R": t.pl / risk if risk and not math.isnan(risk) else math.nan,
                "Commission": t.entry_commission + t.exit_commission,
                "Duration": t.exit_time - t.entry_time, "Bars": t.exit_bar - t.entry_bar,
                "EntryBar": t.entry_bar, "ExitBar": t.exit_bar, "Tag": t.tag,
            })
        cols = ["ID", "Side", "Lots", "Units", "EntryTime", "EntryPrice", "ExitTime", "ExitPrice",
                "SL", "TP", "ExitReason", "Pips", "PnL", "R", "Commission", "Duration", "Bars",
                "EntryBar", "ExitBar", "Tag"]
        return pd.DataFrame(rows, columns=cols)

    # ------------------------------------------------------------------ #
    def stats_table(self) -> pd.DataFrame:
        """Statistics as formatted text, grouped by section."""
        rows = [(sec, name, format_value(self.stats.get(name), kind, self.currency))
                for sec, items in SECTIONS.items() for name, kind in items]
        return pd.DataFrame(rows, columns=["Section", "Statistic", "Value"]).set_index(["Section", "Statistic"])

    def save_report(self, path: str, tz: str | None = None, max_chart_candles: int = 80_000) -> str:
        """
        Write a self-contained HTML report (works offline). Returns the path.
        tz: timezone for all times in the report, e.g. "Asia/Kolkata" (default: the
        strategy's _timezone, else UTC).
        """
        from .report import build_report
        html = build_report(self, tz=tz or self.timezone, max_chart_candles=max_chart_candles)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        return path

    def summary(self) -> str:
        keys = ["Net profit", "Return %", "Max drawdown %", "Sharpe ratio", "Total trades",
                "Win rate %", "Profit factor", "Expectancy (R)"]
        lines = [f"{self.strategy_name} on {self.pair} {self.interval or ''}  "
                 f"{format_value(self.stats['Start'], 'date')} to {format_value(self.stats['End'], 'date')}"]
        lines += [f"  {k:<18}{format_value(self.stats.get(k), FORMATS[k], self.currency)}" for k in keys]
        return "\n".join(lines)

    def __repr__(self) -> str:
        return self.summary()
