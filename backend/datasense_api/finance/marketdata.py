"""Provider-neutral market-data transforms with explicit point-in-time rules."""
from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


def _normalise_dates(values: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(values, errors="coerce", utc=True)
    return parsed.dt.tz_convert(None).dt.normalize()


def build_security_master(frame: pd.DataFrame) -> pd.DataFrame:
    """Standardise security identifiers and return one consistent row per ticker."""
    if "ticker" not in frame.columns:
        raise ValueError("Security master input must contain a ticker column.")
    result = frame.copy()
    result["ticker"] = result["ticker"].astype("string").str.strip().str.upper()
    if result["ticker"].isna().any() or result["ticker"].eq("").any():
        raise ValueError("Security master contains a missing or blank ticker.")
    for column in ("isin", "currency", "exchange", "sector", "asset_class"):
        if column in result.columns:
            result[column] = result[column].astype("string").str.strip()
            if column in {"isin", "currency", "exchange", "asset_class"}:
                result[column] = result[column].str.upper()
    if "isin" in result.columns:
        invalid = result["isin"].notna() & ~result["isin"].str.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", na=False)
        if invalid.any():
            raise ValueError("Security master contains an invalid ISIN format.")
    attributes = [column for column in result.columns if column != "ticker"]
    for ticker, group in result.groupby("ticker", sort=False, dropna=False):
        conflicts = [column for column in attributes if group[column].dropna().nunique() > 1]
        if conflicts:
            raise ValueError(f"Ticker {ticker} has conflicting security attributes: {', '.join(conflicts)}.")
    return result.drop_duplicates(subset=["ticker"], keep="last").reset_index(drop=True)


def compute_returns(prices: pd.DataFrame, method: str = "simple") -> pd.DataFrame:
    """Calculate per-security returns from close prices without forward filling."""
    required = {"ticker", "date", "close"}
    if not required.issubset(prices.columns):
        raise ValueError("Prices must contain ticker, date and close columns.")
    if method not in {"simple", "log"}:
        raise ValueError("method must be 'simple' or 'log'.")
    result = prices.copy()
    result["ticker"] = result["ticker"].astype("string").str.strip().str.upper()
    result["date"] = _normalise_dates(result["date"])
    if result["ticker"].isna().any() or result["ticker"].eq("").any():
        raise ValueError("Prices contain missing or blank tickers.")
    result["close"] = pd.to_numeric(result["close"], errors="coerce")
    if result[["ticker", "date", "close"]].isna().any().any():
        raise ValueError("Prices contain missing tickers, invalid dates or non-numeric closes.")
    if (result["close"] <= 0).any():
        raise ValueError("Close prices must be positive to calculate returns.")
    if result.duplicated(["ticker", "date"]).any():
        raise ValueError("Prices contain duplicate ticker/date observations.")
    result = result.sort_values(["ticker", "date"], kind="stable").reset_index(drop=True)
    previous = result.groupby("ticker", sort=False)["close"].shift(1)
    result["return"] = result["close"].div(previous).sub(1) if method == "simple" else np.log(result["close"].div(previous))
    return result


def filter_fundamentals_as_of(fundamentals: pd.DataFrame, as_of: str | pd.Timestamp, available_date_column: str = "available_date") -> pd.DataFrame:
    """Exclude fundamental observations not publicly available by the as-of date."""
    if available_date_column not in fundamentals.columns:
        raise ValueError(f"Point-in-time fundamentals require '{available_date_column}' to prevent look-ahead bias.")
    cutoff = pd.to_datetime(as_of, errors="raise", utc=True).tz_convert(None).normalize()
    result = fundamentals.copy()
    available = _normalise_dates(result[available_date_column])
    if available.isna().any():
        raise ValueError("Fundamentals contain invalid public-availability dates.")
    result[available_date_column] = available
    return result.loc[available <= cutoff].copy()


def convert_currency(
    frame: pd.DataFrame,
    fx_rates: pd.DataFrame,
    target: str = "USD",
    value_columns: Iterable[str] = ("open", "high", "low", "close", "adjusted_close", "adj_close", "market_value", "value"),
) -> pd.DataFrame:
    """Convert monetary columns using exact-date FX rates; never forward-fill.

    FX schema: base_currency, quote_currency, date, rate. Rate means quote
    currency units per one base currency unit. Direct and inverse pairs work.
    """
    if not {"currency", "date"}.issubset(frame.columns):
        raise ValueError("Currency conversion input must contain currency and date columns.")
    if not {"base_currency", "quote_currency", "date", "rate"}.issubset(fx_rates.columns):
        raise ValueError("FX rates must contain base_currency, quote_currency, date and rate.")
    target = str(target).strip().upper()
    if not target:
        raise ValueError("Target currency must not be blank.")
    columns = [column for column in value_columns if column in frame.columns]
    if not columns:
        raise ValueError("No supported monetary value columns were found to convert.")

    result = frame.copy()
    result["currency"] = result["currency"].astype("string").str.strip().str.upper()
    result["_fx_date"] = _normalise_dates(result["date"])
    fx = fx_rates.copy()
    fx["base_currency"] = fx["base_currency"].astype("string").str.strip().str.upper()
    fx["quote_currency"] = fx["quote_currency"].astype("string").str.strip().str.upper()
    fx["_fx_date"] = _normalise_dates(fx["date"])
    fx["rate"] = pd.to_numeric(fx["rate"], errors="coerce")
    if fx[["base_currency", "quote_currency", "_fx_date", "rate"]].isna().any().any() or (fx["rate"] <= 0).any() or (~np.isfinite(fx["rate"])).any():
        raise ValueError("FX rates contain missing fields or non-positive/non-finite rates.")
    if fx.duplicated(["base_currency", "quote_currency", "_fx_date"]).any():
        raise ValueError("FX rates contain duplicate currency-pair/date observations.")
    direct = {
        (base, quote, date): float(rate)
        for base, quote, date, rate in zip(fx["base_currency"], fx["quote_currency"], fx["_fx_date"], fx["rate"])
    }

    rates: list[float] = []
    missing: list[str] = []
    for currency, date in zip(result["currency"], result["_fx_date"]):
        if pd.isna(currency) or pd.isna(date):
            rates.append(np.nan)
        elif currency == target:
            rates.append(1.0)
        elif (currency, target, date) in direct:
            rates.append(direct[(currency, target, date)])
        elif (target, currency, date) in direct:
            rates.append(1.0 / direct[(target, currency, date)])
        else:
            rates.append(np.nan)
            missing.append(f"{currency} on {date.date().isoformat()}")
    result["fx_rate"] = rates
    if result["fx_rate"].isna().any():
        examples = ", ".join(missing[:5]) or "unknown currency/date"
        raise ValueError(f"Missing exact-date FX rates for {int(result['fx_rate'].isna().sum())} row(s): {examples}.")
    for column in columns:
        result[column] = pd.to_numeric(result[column], errors="raise") * result["fx_rate"]
    result["currency"] = target
    return result.drop(columns=["_fx_date"])
