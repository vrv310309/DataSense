from __future__ import annotations

import numpy as np
import pandas as pd

from backend.datasense_api.finance.validation import (
    check_trading_calendar,
    detect_stale_prices,
    validate_market_data,
    validate_returns,
)


def test_market_data_accepts_consistent_ohlcv():
    frame = pd.DataFrame({
        "ticker": ["ABC", "ABC"],
        "date": ["2026-01-02", "2026-01-05"],
        "open": [10.0, 11.0],
        "high": [12.0, 13.0],
        "low": [9.0, 10.0],
        "close": [11.0, 12.0],
        "volume": [100, 120],
    })
    report = validate_market_data(frame)
    assert report["valid"] is True
    assert report["metrics"]["rows"] == 2
    assert report["metrics"]["tickers"] == 1


def test_market_data_flags_duplicate_dates_and_impossible_ohlc():
    frame = pd.DataFrame({
        "ticker": ["abc", "ABC"],
        "date": ["2026-01-02", "2026-01-02"],
        "open": [10.0, 10.0],
        "high": [9.0, 8.0],
        "low": [11.0, 9.0],
        "close": [10.0, 10.0],
    })
    report = validate_market_data(frame)
    codes = {item["code"] for item in report["issues"]}
    assert report["valid"] is False
    assert {"duplicate_ticker_date", "high_below_low", "high_below_open_or_close", "low_above_open_or_close"} <= codes


def test_market_data_flags_negative_prices_and_invalid_dates():
    frame = pd.DataFrame({"ticker": ["ABC", ""], "date": ["2026-01-02", "not-a-date"], "close": [-1.0, 10.0]})
    codes = {item["code"] for item in validate_market_data(frame)["issues"]}
    assert {"missing_ticker", "invalid_date", "negative_value"} <= codes


def test_return_validation_flags_impossible_infinite_and_suspicious_values():
    returns = pd.Series([0.05, -1.2, np.inf, 1.4], name="daily_return")
    report = validate_returns(returns)
    codes = {item["code"] for item in report["issues"]}
    assert report["valid"] is False
    assert {"return_below_minus_100_percent", "non_finite_return", "suspicious_return_outlier"} <= codes


def test_calendar_reports_missing_sessions_and_weekend_rows():
    frame = pd.DataFrame({
        "ticker": ["ABC", "ABC", "ABC"],
        "date": ["2026-01-02", "2026-01-04", "2026-01-06"],
    })
    calendar = pd.to_datetime(["2026-01-02", "2026-01-05", "2026-01-06"])
    report = check_trading_calendar(frame, calendar)
    codes = {item["code"] for item in report["issues"]}
    assert {"non_trading_session", "weekend_observation", "missing_trading_sessions"} <= codes
    assert report["metrics"]["missing_sessions_by_ticker"][0]["missing_sessions"] == 1


def test_stale_prices_flag_repeated_closes_over_threshold():
    frame = pd.DataFrame({
        "ticker": ["ABC"] * 4,
        "date": pd.date_range("2026-01-01", periods=4, freq="D"),
        "close": [10.0, 10.0, 10.0, 10.0],
    })
    report = detect_stale_prices(frame, max_stale_days=3)
    assert report["warning_count"] == 1
    assert report["metrics"]["stale_price_runs"][0]["stale_days"] >= 3
