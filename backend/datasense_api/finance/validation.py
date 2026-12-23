"""Deterministic validation for uploaded financial and market datasets."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import numpy as np
import pandas as pd

from .dates import parse_calendar_dates, to_calendar_dates


def _date_values(values: pd.Series, *, date1904: bool = False, date_order: str = "auto") -> pd.Series:
    return to_calendar_dates(values, date1904=date1904, date_order=date_order)


def _issue(code: str, severity: str, message: str, rows: Iterable[int] = ()) -> dict[str, Any]:
    return {"code": code, "severity": severity, "message": message, "rows": list(rows)[:100]}


def _report(issues: list[dict[str, Any]], **metrics: Any) -> dict[str, Any]:
    return {
        "valid": not any(item["severity"] == "error" for item in issues),
        "error_count": sum(item["severity"] == "error" for item in issues),
        "warning_count": sum(item["severity"] == "warning" for item in issues),
        "issues": issues,
        "metrics": metrics,
    }


def validate_market_data(frame: pd.DataFrame) -> dict[str, Any]:
    """Check long-form OHLCV data using ticker/date/close as required fields."""
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("Market data must be supplied as a pandas DataFrame.")
    if frame.empty:
        return _report([_issue("empty_dataset", "error", "The market-data dataset is empty.")])
    required = {"ticker", "date", "close"}
    missing = sorted(required.difference(frame.columns))
    if missing:
        return _report([_issue("missing_required_columns", "error", "Required columns are missing: " + ", ".join(missing) + ".")])

    issues: list[dict[str, Any]] = []
    ticker = frame["ticker"].astype("string").str.strip().str.upper()
    dates = _date_values(frame["date"])
    invalid_ticker = ticker.isna() | ticker.eq("")
    invalid_date = dates.isna()
    if invalid_ticker.any():
        issues.append(_issue("missing_ticker", "error", "Rows contain a missing or blank ticker.", np.flatnonzero(invalid_ticker).tolist()))
    if invalid_date.any():
        issues.append(_issue("invalid_date", "error", "Rows contain dates that cannot be parsed.", np.flatnonzero(invalid_date).tolist()))

    keys = pd.DataFrame({"ticker": ticker, "date": dates})
    duplicate = keys.duplicated(["ticker", "date"], keep=False) & ~invalid_ticker & ~invalid_date
    if duplicate.any():
        issues.append(_issue("duplicate_ticker_date", "error", "A ticker has more than one observation for the same date.", np.flatnonzero(duplicate).tolist()))

    numeric_columns = [name for name in ("open", "high", "low", "close", "adjusted_close", "adj_close", "volume") if name in frame.columns]
    numeric: dict[str, pd.Series] = {}
    for column in numeric_columns:
        # Booleans are not prices: pd.to_numeric(True) == 1 would silently
        # turn a True/False column into 1.0/0.0 observations.
        boolean = frame[column].map(lambda v: isinstance(v, (bool, np.bool_))).astype(bool)
        values = pd.to_numeric(frame[column], errors="coerce")
        if boolean.any():
            issues.append(_issue("boolean_value", "error", f"'{column}' contains boolean values, not numbers.", np.flatnonzero(boolean).tolist()))
            values = values.mask(boolean).astype(float)
        numeric[column] = values
        bad = values.notna() & ~np.isfinite(values)
        if bad.any():
            issues.append(_issue("non_finite_value", "error", f"'{column}' contains infinite values.", np.flatnonzero(bad).tolist()))
        if column in {"open", "high", "low", "close", "adjusted_close", "adj_close"}:
            non_positive = values <= 0
            if non_positive.any():
                issues.append(_issue("non_positive_price", "error", f"'{column}' contains zero or negative prices.", np.flatnonzero(non_positive).tolist()))
        else:
            negative = values < 0
            if negative.any():
                issues.append(_issue("negative_value", "error", f"'{column}' contains negative values.", np.flatnonzero(negative).tolist()))
        if column in {"close", "open", "high", "low"} and values.isna().any():
            severity = "error" if column == "close" else "warning"
            issues.append(_issue("missing_price", severity, f"'{column}' has missing or non-numeric observations.", np.flatnonzero(values.isna()).tolist()))

    if all(name in numeric for name in ("open", "high", "low", "close")):
        o, h, l, c = (numeric[name] for name in ("open", "high", "low", "close"))
        bad_range = h.notna() & l.notna() & (h < l)
        if bad_range.any():
            issues.append(_issue("high_below_low", "error", "High is below low.", np.flatnonzero(bad_range).tolist()))
        bad_high = h.notna() & o.notna() & c.notna() & (h < pd.concat([o, c], axis=1).max(axis=1))
        if bad_high.any():
            issues.append(_issue("high_below_open_or_close", "error", "High is below the open or close.", np.flatnonzero(bad_high).tolist()))
        bad_low = l.notna() & o.notna() & c.notna() & (l > pd.concat([o, c], axis=1).min(axis=1))
        if bad_low.any():
            issues.append(_issue("low_above_open_or_close", "error", "Low is above the open or close.", np.flatnonzero(bad_low).tolist()))

    return _report(
        issues,
        rows=int(len(frame)),
        tickers=int(ticker[~invalid_ticker].nunique()),
        date_min=None if dates.dropna().empty else dates.min().date().isoformat(),
        date_max=None if dates.dropna().empty else dates.max().date().isoformat(),
        duplicate_ticker_dates=int(duplicate.sum()),
    )


def validate_returns(returns: pd.Series | pd.DataFrame, suspicious_threshold: float = 1.0) -> dict[str, Any]:
    """Flag returns below -100%, non-finite values and unusually large moves."""
    if not np.isfinite(suspicious_threshold) or suspicious_threshold <= 0:
        raise ValueError("suspicious_threshold must be a finite positive number.")
    frame = returns.to_frame(name=returns.name or "return") if isinstance(returns, pd.Series) else returns
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("Returns must be a pandas Series or DataFrame.")
    issues: list[dict[str, Any]] = []
    numeric_columns = frame.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_columns:
        return _report([_issue("no_numeric_returns", "error", "No numeric return columns were found.")])
    below_floor: list[int] = []
    non_finite: list[int] = []
    outliers: list[int] = []
    for column in numeric_columns:
        values = pd.to_numeric(frame[column], errors="coerce")
        below_floor.extend(np.flatnonzero(values < -1.0).tolist())
        non_finite.extend(np.flatnonzero(values.notna() & ~np.isfinite(values)).tolist())
        outliers.extend(np.flatnonzero(values.abs() > suspicious_threshold).tolist())
    if below_floor:
        issues.append(_issue("return_below_minus_100_percent", "error", "Returns below -100% are not valid for ordinary long-only cash securities.", sorted(set(below_floor))))
    if non_finite:
        issues.append(_issue("non_finite_return", "error", "Returns contain infinite values.", sorted(set(non_finite))))
    if outliers:
        issues.append(_issue("suspicious_return_outlier", "warning", f"Absolute returns exceed the review threshold of {suspicious_threshold:.2%}.", sorted(set(outliers))))
    return _report(issues, rows=int(len(frame)), numeric_columns=numeric_columns, suspicious_threshold=float(suspicious_threshold))


def check_trading_calendar(
    frame: pd.DataFrame,
    calendar: Iterable[Any],
    *,
    date1904: bool = False,
    date_order: str = "auto",
) -> dict[str, Any]:
    """Compare observed dates with an explicitly supplied exchange-session calendar.

    Calendar entries are read with the same ``date1904``/``date_order`` rules
    as the records. Any entry that cannot be parsed is an error: silently
    dropping it would make a half-broken calendar look authoritative.
    """
    if not {"ticker", "date"}.issubset(frame.columns):
        raise ValueError("Market data must contain ticker and date columns.")
    entries = list(calendar)
    parsed, _notes = parse_calendar_dates(
        pd.Series(entries, dtype="object"), date1904=date1904, date_order=date_order
    )
    invalid = [entries[i] for i in np.flatnonzero(parsed.isna())]
    if invalid:
        shown = ", ".join(repr(value) for value in invalid[:5])
        raise ValueError(
            f"Trading calendar contains {len(invalid)} entr"
            f"{'y' if len(invalid) == 1 else 'ies'} that could not be read as dates: {shown}."
        )
    sessions = parsed.drop_duplicates().sort_values()
    if sessions.empty:
        raise ValueError("Provide at least one valid trading-calendar session.")
    observed = pd.DataFrame({
        "ticker": frame["ticker"].astype("string").str.strip().str.upper(),
        "date": _date_values(frame["date"]),
        "row": np.arange(len(frame), dtype=int),
    }).dropna(subset=["ticker", "date"])
    session_set = set(sessions.tolist())
    non_sessions = observed[~observed["date"].isin(session_set)]
    weekend = observed[observed["date"].dt.dayofweek >= 5]
    missing: list[dict[str, Any]] = []
    for symbol, group in observed.groupby("ticker", sort=True):
        first, last = group["date"].min(), group["date"].max()
        expected = sessions[(sessions >= first) & (sessions <= last)]
        actual = set(group["date"].tolist())
        absent = [value for value in expected if value not in actual]
        if absent:
            missing.append({"ticker": str(symbol), "missing_sessions": len(absent), "sample_dates": [value.date().isoformat() for value in absent[:20]]})
    issues: list[dict[str, Any]] = []
    if not non_sessions.empty:
        issues.append(_issue("non_trading_session", "warning", "Observations include dates absent from the supplied trading calendar.", non_sessions["row"].tolist()))
    if not weekend.empty:
        issues.append(_issue("weekend_observation", "warning", "Observations include Saturday or Sunday dates.", weekend["row"].tolist()))
    if missing:
        issues.append(_issue("missing_trading_sessions", "warning", "Expected exchange sessions are missing between the first and last observation for one or more tickers."))
    return _report(issues, calendar_sessions=int(len(sessions)), non_session_rows=int(len(non_sessions)), weekend_rows=int(len(weekend)), missing_sessions_by_ticker=missing)


def detect_stale_prices(frame: pd.DataFrame, max_stale_days: int = 3) -> dict[str, Any]:
    """Flag unchanged closes spanning at least max_stale_days calendar days."""
    if max_stale_days < 1:
        raise ValueError("max_stale_days must be at least 1.")
    if not {"ticker", "date", "close"}.issubset(frame.columns):
        raise ValueError("Market data must contain ticker, date and close columns.")
    work = pd.DataFrame({
        "ticker": frame["ticker"].astype("string").str.strip().str.upper(),
        "date": _date_values(frame["date"]),
        "close": pd.to_numeric(frame["close"], errors="coerce"),
    }).dropna(subset=["ticker", "date", "close"]).sort_values(["ticker", "date"], kind="stable")
    findings: list[dict[str, Any]] = []
    for symbol, group in work.groupby("ticker", sort=True):
        run_start = None
        previous = None
        run_rows = 0
        for row in group.itertuples(index=False):
            if previous is not None and row.close == previous.close:
                if run_start is None:
                    run_start, run_rows = previous.date, 2
                else:
                    run_rows += 1
            else:
                if run_start is not None:
                    days = (previous.date - run_start).days
                    if days >= max_stale_days and run_rows >= 3:
                        findings.append({"ticker": str(symbol), "start_date": run_start.date().isoformat(), "end_date": previous.date.date().isoformat(), "unchanged_observations": run_rows, "stale_days": int(days)})
                run_start, run_rows = None, 0
            previous = row
        if run_start is not None and previous is not None:
            days = (previous.date - run_start).days
            if days >= max_stale_days and run_rows >= 3:
                findings.append({"ticker": str(symbol), "start_date": run_start.date().isoformat(), "end_date": previous.date.date().isoformat(), "unchanged_observations": run_rows, "stale_days": int(days)})

    issues = [] if not findings else [_issue("stale_price", "warning", "Prices remain unchanged across a period that meets the configured stale-price threshold.")]
    report = _report(issues, stale_price_runs=findings, max_stale_days=int(max_stale_days))
    # Keep the findings available at the top level for callers that consume this
    # focused detector directly; the nested metrics shape remains API-compatible.
    report["stale_price_runs"] = findings
    return report
