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
    taken: set[str] = set(str(c) for c in frame.columns if canonical_name(c) == str(c))
    rename: dict[object, str] = {}
    for column in frame.columns:
        canon = canonical_name(column)
        if canon is None:
            continue
        if str(column) == canon:           # already canonical: always keep as-is
            mapping[str(column)] = canon
            continue
        if canon in taken:                 # a canonical column already exists; leave this one alone
            continue
        taken.add(canon)
        rename[column] = canon
        mapping[str(column)] = canon
    return frame.rename(columns=rename), mapping
