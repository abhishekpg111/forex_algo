"""
Run a backtest from the command line and write an HTML report.

Examples
  python backtest.py --list
  python backtest.py ma_cross EURUSD -i 1h --start 2024-01-01 --end 2025-01-01
  python backtest.py rsi_reversal GBPJPY -i 15m -p 6mo --param risk=0.005 --param sl_atr=2
  python backtest.py donchian_breakout USDJPY -i 4h -p 5y --commission 3.5 --open
"""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backtester import run_backtest  # noqa: E402
from strategies import get_strategy, list_strategies  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Backtest a forex strategy and create an HTML report")
    ap.add_argument("strategy", nargs="?", help="strategy name, see --list")
    ap.add_argument("pair", nargs="?", help="e.g. EURUSD")
    ap.add_argument("--list", action="store_true", help="list available strategies and their parameters")
    ap.add_argument("-i", "--interval", default="1h")
    ap.add_argument("-p", "--period", default="1y", help="e.g. 6mo, 1y, 5y (ignored with --start)")
    ap.add_argument("--start", help="start date, e.g. 2023-01-01")
    ap.add_argument("--end", help="end date (default: now)")
    ap.add_argument("--param", action="append", default=[], metavar="NAME=VALUE",
                    help="override a strategy parameter (repeatable)")
    ap.add_argument("--cash", type=float, default=10_000)
    ap.add_argument("--currency", default="USD", help="account currency")
    ap.add_argument("--leverage", type=float, default=30)
    ap.add_argument("--commission", type=float, default=0.0,
                    help="commission per standard lot per side, in account currency")
    ap.add_argument("--cache-dir", default="data")
    ap.add_argument("--tz", help="timezone for report times, e.g. Asia/Kolkata (default: strategy's, else UTC)")
    ap.add_argument("--report", help="report path (default: reports/<strategy>_<pair>_<interval>.html)")
    ap.add_argument("--trades-csv", help="also save the trade list as CSV")
    ap.add_argument("--open", action="store_true", help="open the report in a browser")
    a = ap.parse_args()

    if a.list:
        for name, cls in list_strategies().items():
            doc = (cls.__doc__ or "").strip().splitlines()[0] if cls.__doc__ else ""
            print(f"{name}  ({cls.__name__})\n    {doc}")
            print("    parameters: " + ", ".join(f"{k}={v}" for k, v in cls.get_params().items()))
        return
    if not a.strategy or not a.pair:
        ap.error("give a strategy and a pair, or use --list")

    params = {}
    for item in a.param:
        if "=" not in item:
            ap.error(f"--param expects NAME=VALUE, got '{item}'")
        k, v = item.split("=", 1)
        params[k.strip()] = v.strip()

    cls = get_strategy(a.strategy)
    result = run_backtest(cls, a.pair, a.interval, a.period, start=a.start, end=a.end,
                          params=params, cash=a.cash, account_currency=a.currency,
                          leverage=a.leverage, commission_per_lot=a.commission,
                          cache_dir=a.cache_dir)
    print(result.summary())

    path = a.report or os.path.join("reports", f"{a.strategy}_{a.pair.upper()}_{a.interval}.html")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    result.save_report(path, tz=a.tz)
    print(f"\nReport: {os.path.abspath(path)}")
    if a.trades_csv:
        result.trades.to_csv(a.trades_csv, index=False)
        print(f"Trades: {os.path.abspath(a.trades_csv)}")
    if a.open:
        webbrowser.open("file://" + os.path.abspath(path))


if __name__ == "__main__":
    main()
