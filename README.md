# forex-candles

Fetch forex OHLCV candles from [Dukascopy](https://www.dukascopy.com/swiss/english/marketwatch/historical/)
(free history back to about 2003 for major pairs) for backtesting, and optionally render a
TradingView-style candlestick chart (light mode by default) as a PNG.

![Sample chart](docs/sample_chart.png)

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```python
from forex_candles import get_forex_candles

# Last month of 1h bid candles
df = get_forex_candles("EURUSD", interval="1h", period="1mo")

# An explicit backtest range, cached to disk so re-runs skip the download
df = get_forex_candles("GBPJPY", "15m", start="2022-01-01", end="2024-01-01", cache_dir="data")

# Candles plus a chart image (PNG bytes, also saved to a file)
df, png = get_forex_candles("USDJPY", "4h", "6mo", return_chart=True, save_path="usdjpy.png")
```

Command line:

```bash
python forex_candles.py EURUSD -i 1h -p 1mo --chart eurusd.png
python forex_candles.py GBPUSD -i 5m --start 2023-01-01 --end 2023-06-30 --csv gbpusd.csv
```

## Options

| Option | Values |
|---|---|
| `interval` | `1m 5m 10m 15m 30m 1h 4h 1d 1wk 1mo` (served by Dukascopy) and `2m 3m 45m 2h 3h 6h 12h` (built from smaller candles) |
| `period` | `1d 5d 1wk 1mo 3mo 6mo 1y 2y 5y 10y 20y ytd`, ignored when `start` is given |
| `start`, `end` | Dates such as `"2023-01-01"`, in UTC; `end` defaults to now |
| `price` | `bid` (default, matches TradingView forex charts), `ask` or `mid` |
| `theme` | `light` (default) or `dark` |
| `max_candles` | How many of the latest candles the chart draws (default 200); the returned data is never cut |
| `cache_dir` | Folder where downloads are saved as CSV and reused |

## Notes

- Times are UTC. Daily candles run midnight to midnight UTC, so there is a short Sunday
  candle each week; brokers and TradingView usually close the day at 5pm New York time.
- Volume is Dukascopy's tick volume.
- For realistic backtests, enter at the ask and exit at the bid to account for the spread.
