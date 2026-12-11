from __future__ import annotations

import pandas as pd

from backend.datasense_api.finance_routes import (
    FinanceValidationRequest,
    validate_finance_dataset,
)


def test_finance_validation_api_marks_non_market_data_as_not_applicable():
    payload = FinanceValidationRequest(records=[
        {"Metric": "Revenue", "FY2025": 120.0},
        {"Metric": "EBITDA", "FY2025": 35.0},
    ])
    result = validate_finance_dataset(payload)
    assert result["applicable"] is False
    assert result["dataset"] == {"rows": 2, "columns": 2}


def test_finance_validation_api_returns_market_data_health():
    payload = FinanceValidationRequest(records=[
        {"ticker": "ABC", "date": "2026-01-02", "open": 10, "high": 12, "low": 9, "close": 11},
        {"ticker": "ABC", "date": "2026-01-02", "open": 10, "high": 12, "low": 9, "close": 11},
    ])
    result = validate_finance_dataset(payload)
    assert result["applicable"] is True
    assert result["market_data"]["valid"] is False
    assert any(item["code"] == "duplicate_ticker_date" for item in result["market_data"]["issues"])
    assert "stale_prices" in result

def test_finance_validation_api_checks_return_series_when_present():
    payload = FinanceValidationRequest(records=[
        {"ticker": "ABC", "date": "2026-01-02", "close": 10, "returns": 0.05},
        {"ticker": "ABC", "date": "2026-01-05", "close": 9, "returns": -1.2},
    ])
    result = validate_finance_dataset(payload)
    assert result["return_checks"]["valid"] is False
    assert any(item["code"] == "return_below_minus_100_percent" for item in result["return_checks"]["issues"])


def test_finance_validation_api_uses_explicit_calendar_only():
    records = [
        {"ticker": "ABC", "date": "2026-01-02", "close": 10},
        {"ticker": "ABC", "date": "2026-01-06", "close": 11},
    ]
    payload = FinanceValidationRequest(records=records, calendar=["2026-01-02", "2026-01-05", "2026-01-06"])
    result = validate_finance_dataset(payload)
    assert result["trading_calendar"]["metrics"]["missing_sessions_by_ticker"][0]["missing_sessions"] == 1
