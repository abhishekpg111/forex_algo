# forex_algo

A forex backtesting platform in Python:

- **Data:** free bid and ask candles from [Dukascopy](https://www.dukascopy.com/swiss/english/marketwatch/historical/),
  back to about 2003 for major pairs, cached locally.
- **Engine:** a bar-by-bar forex backtester that pays each candle's real spread, supports
  stop-loss, take-profit, trailing stops, risk-based position sizing, leverage, commission,
  and converts profit into your account currency.
- **Strategies:** plain Python classes. Drop a file into `strategies/` and it's picked up.
- **Reports:** a self-contained HTML report with TradingView-style interactive charts
  (trades on the price chart, equity, drawdown), statistics, monthly returns and a trade list.

![Sample report](docs/sample_report.png)

## Setup

```bash
pip install -r requirements.txt
```

## Run a backtest

```bash
python backtest.py --list                                   # strategies and their parameters
python backtest.py ma_cross EURUSD -i 1h --start 2024-01-01 --end 2025-01-01
python backtest.py rsi_reversal GBPJPY -i 15m -p 6mo --param risk=0.005 --param sl_atr=2
python backtest.py donchian_breakout USDJPY -i 4h -p 5y --commission 3.5 --open
```

The report is written to `reports/<strategy>_<pair>_<interval>.html` (change it with `--report`).
Downloads are cached in `data/`, so re-running is fast.

| Option | Meaning |
|---|---|
| `-i`, `--interval` | `1m 2m 3m 5m 10m 15m 30m 45m 1h 2h 3h 4h 6h 12h 1d 1wk 1mo` |
| `-p`, `--period` / `--start`, `--end` | `1mo 3mo 6mo 1y 2y 5y 10y 20y ytd`, or explicit dates (UTC) |
| `--param NAME=VALUE` | override a strategy parameter (repeatable) |
| `--cash`, `--currency` | starting balance and account currency (default 10,000 USD) |
| `--leverage` | default 30 (1:30) |
| `--commission` | per standard lot per side, in account currency |
| `--trades-csv FILE` | also save the trade list as CSV |

From Python:

```python
from backtester import run_backtest
from strategies import MACross

result = run_backtest(MACross, "EURUSD", "1h", start="2024-01-01", end="2025-01-01",
                      params={"fast": 10, "slow": 30}, cash=10_000, commission_per_lot=3.5)
print(result)                 # summary
result.stats                  # every statistic as a dict
result.trades                 # DataFrame of trades
result.equity                 # equity, balance and drawdown per bar
result.monthly                # monthly returns table
result.save_report("report.html")
```

## Write a strategy

Copy `strategies/_template.py` to `strategies/my_strategy.py`:

```python
from backtester import EMA, Strategy, crossover, crossunder

class MyStrategy(Strategy):
    """One-line description shown in the report."""
    fast = 20                 # parameters are class attributes
    slow = 50
    risk = 0.01

    def init(self):           # runs once: compute indicators
        self.f = self.I(EMA, self.data.Close, self.fast, name=f"EMA {self.fast}")
        self.s = self.I(EMA, self.data.Close, self.slow, name=f"EMA {self.slow}")

    def next(self):           # runs after every candle closes
        if crossover(self.f, self.s):
            self.buy(risk=self.risk, sl_pips=30, tp_pips=60)
        elif crossunder(self.f, self.s):
            self.sell(risk=self.risk, sl_pips=30, tp_pips=60)
```

Then run `python backtest.py my_strategy EURUSD -i 1h -p 1y`.

**Inside a strategy**

| | |
|---|---|
| `self.data.Open/High/Low/Close/Volume` | bid prices; `AskOpen/AskHigh/AskLow/AskClose` for ask. `x[-1]` is the latest closed candle |
| `self.data.time`, `self.data.index` | current candle time, all times so far |
| `self.I(func, *args, name=, overlay=, plot=)` | register an indicator: computed once, drawn in the report |
| `self.buy(...)`, `self.sell(...)` | market order, filled at the next candle's open |
| sizing | one of `units=`, `lots=` (1 lot = 100,000) or `risk=` (fraction of equity lost at the stop) |
| exits | `sl=`/`tp=` as prices, or `sl_pips=`/`tp_pips=`; `trail_pips=` for a trailing stop |
| `self.position` | `.units`, `.is_long`, `.is_short`, `.pl`, `.close()` |
| `self.trades` | open trades; change `trade.sl` / `trade.tp`, or `trade.close()` |
| `self.equity`, `self.balance`, `self.pip`, `self.pair`, `self.i` | account and context |

Indicators in `backtester.indicators`: `SMA`, `EMA`, `RSI`, `ATR`, `HIGHEST`, `LOWEST`,
`BOLLINGER`, plus `crossover` / `crossunder`. Any function returning an array works with `self.I`.

**Included strategies:** `ma_cross` (EMA crossover, always in the market), `rsi_reversal`
(RSI mean reversion with ATR stop and target), `donchian_breakout` (channel breakout with an
ATR trailing stop). They're examples of how to write strategies, not recommendations: none of
them is profitable after costs in the tests run so far.

## How the engine works

- Signals use completed candles; orders fill at the **next candle's open**.
- **Buys fill at the ask and sells at the bid**, using each candle's real spread from Dukascopy.
- Stop-loss and take-profit are checked against each candle's range (longs on bid prices,
  shorts on ask prices). A gap past a level fills at the open. If one candle touches both
  levels, the stop-loss is assumed to be hit first.
- Profit is converted to the account currency at each candle's rate (for example yen to dollars
  for USD/JPY; crosses like EUR/GBP fetch GBP/USD automatically).
- Orders are refused, and listed in the report, if they lack margin, round to zero size,
  or have a stop on the wrong side.
- Not modelled: overnight swap fees, slippage beyond the spread, partial fills.

**Daily candles** close at 5pm New York like brokers and TradingView. That's also the
daily rollover, when spreads widen sharply (often 5–20+ pips), so daily-timeframe strategies
that enter at the open pay that wider spread.

## Charts and data only

`forex_candles.py` still works on its own: fetch candles and draw a TradingView-style PNG.

```bash
python forex_candles.py EURUSD -i 1h -p 1mo --chart eurusd.png
```

```python
from forex_candles import get_forex_candles
df = get_forex_candles("GBPJPY", "15m", start="2022-01-01", end="2024-01-01", cache_dir="data")
```

## Tests

```bash
python -m pytest tests
```

## Licences

Report charts use [TradingView Lightweight Charts™](https://www.tradingview.com/lightweight-charts/)
(Apache 2.0, bundled in `backtester/assets/`).
