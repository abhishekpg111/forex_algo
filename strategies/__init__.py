"""
Strategy library. Every Strategy subclass in a module of this package (files not
starting with "_") is found automatically.

    from strategies import get_strategy, list_strategies
    cls = get_strategy("ma_cross")      # by file name or class name
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil

from backtester import Strategy


def list_strategies() -> dict[str, type[Strategy]]:
    """Map of strategy name (file name, or class name when a file has several) to class."""
    found: dict[str, type[Strategy]] = {}
    for mod_info in pkgutil.iter_modules(__path__):
        if mod_info.name.startswith("_"):
            continue
        mod = importlib.import_module(f"{__name__}.{mod_info.name}")
        classes = [c for _, c in inspect.getmembers(mod, inspect.isclass)
                   if issubclass(c, Strategy) and c is not Strategy and c.__module__ == mod.__name__]
        for c in classes:
            found[mod_info.name if len(classes) == 1 else c.__name__] = c
    return dict(sorted(found.items()))


def get_strategy(name: str) -> type[Strategy]:
    """Find a strategy by file name or class name (case-insensitive)."""
    key = name.lower().replace("-", "_")
    for n, cls in list_strategies().items():
        if key in (n.lower(), cls.__name__.lower()):
            return cls
    raise KeyError(f"No strategy named '{name}'. Available: {list(list_strategies())}")


def __getattr__(attr):  # allow `from strategies import MACross`
    for cls in list_strategies().values():
        if cls.__name__ == attr:
            return cls
    raise AttributeError(attr)
