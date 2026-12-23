"""Header normalisation so 'Ticker', 'Symbol', 'Adj Close' etc. are recognised."""
from __future__ import annotations

import re

import pandas as pd

_CANONICAL = {
    "ticker": "ticker", "symbol": "ticker", "tickersymbol": "ticker", "secid": "ticker",
    "date": "date", "tradedate": "date", "pricedate": "date", "asofdate": "date",
    "close": "close", "closeprice": "close", "closingprice": "close",
    "open": "open", "openprice": "open", "high": "high", "highprice": "high", "low": "low", "lowprice": "low",
    "volume": "volume", "vol": "volume",
    "adjclose": "adjusted_close", "adjustedclose": "adjusted_close", "adjclosingprice": "adjusted_close",
    "return": "return", "returns": "returns", "dailyreturn": "return", "dailyreturns": "returns",
    "isin": "isin", "currency": "currency", "ccy": "currency", "exchange": "exchange",
}


def _key(name: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def canonical_name(name: object) -> str | None:
    return _CANONICAL.get(_key(name))


def normalize_columns(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Rename recognised headers to canonical names. First match wins; duplicates are left alone.

    Returns the renamed frame and a ``{original: canonical}`` mapping for display.
    """
    mapping: dict[str, str] = {}
    taken: set[str] = set()
    new_columns: list[object] = []
    for column in frame.columns:
        canon = canonical_name(column)
        if canon is None:
            new_columns.append(column)
            continue
        if canon in taken:
            # Later duplicate of an already-claimed canonical name. First
            # match wins, in column order, even if this column is already
            # spelled canonically; keep its data under a distinct name so
            # it cannot shadow (or duplicate) the winning column.
            base = f"{column} (duplicate)"
            name, suffix = base, 2
            while name in taken or name in new_columns:
                name = f"{base} {suffix}"
                suffix += 1
            new_columns.append(name)
            continue
        taken.add(canon)
        new_columns.append(canon)
        mapping[str(column)] = canon
    result = frame.copy()
    result.columns = new_columns
    return result, mapping
