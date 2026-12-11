"""Forex helpers: pip sizes, lots and converting profit into the account currency."""

from __future__ import annotations

from typing import Callable, Optional

import numpy as np
import pandas as pd

STANDARD_LOT = 100_000  # units of the base currency


def split_pair(pair: str) -> tuple[str, str]:
    p = pair.upper().replace("/", "").replace("-", "").replace("=X", "")
    if len(p) != 6:
        raise ValueError(f"Expected a 6-letter forex pair like EURUSD, got '{pair}'")
    return p[:3], p[3:]


def pip_size(pair: str) -> float:
    """0.01 for JPY-quoted pairs, 0.0001 for the rest."""
    return 0.01 if split_pair(pair)[1] == "JPY" else 0.0001


def price_decimals(pair: str) -> int:
    return 3 if split_pair(pair)[1] == "JPY" else 5


def conversion_series(pair: str, account_currency: str, data: pd.DataFrame,
                      fetch: Optional[Callable[[str], pd.DataFrame]] = None) -> np.ndarray:
    """
    Factor that turns an amount in the pair's quote currency into the account
    currency, for every bar of `data`.

    * quote == account (EURUSD, USD account): 1
    * base == account (USDJPY, USD account): 1 / price
    * otherwise (EURGBP, USD account): uses GBPUSD or USDGBP closes, fetched with
      `fetch(pair) -> DataFrame` and aligned to `data` by time.
    """
    base, quote = split_pair(pair)
    acc = account_currency.upper()
    n = len(data)
    if quote == acc:
        return np.ones(n)
    if base == acc:
        return 1.0 / data["Close"].to_numpy()
    if fetch is None:
        raise ValueError(f"Converting {quote} to {acc} needs a `fetch` function "
                         f"for {quote}{acc} or {acc}{quote} prices.")
    for symbol, invert in ((f"{quote}{acc}", False), (f"{acc}{quote}", True)):
        try:
            other = fetch(symbol)
        except Exception:
            continue
        if other is None or other.empty:
            continue
        rate = other["Close"].reindex(data.index, method="ffill").bfill().to_numpy()
        return 1.0 / rate if invert else rate
    raise RuntimeError(f"Could not get prices to convert {quote} into {acc}.")
