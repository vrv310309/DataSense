from __future__ import annotations

import pandas as pd
import pytest

from backend.datasense_api.finance.marketdata import (
    build_security_master,
    compute_returns,
    convert_currency,
    filter_fundamentals_as_of,
)


def test_security_master_normalises_identifiers_and_deduplicates():
    frame = pd.DataFrame({
        "ticker": [" abc ", "ABC"],
        "isin": ["US0378331005", "US0378331005"],
        "currency": ["usd", "USD"],
        "exchange": ["nasdaq", "NASDAQ"],
        "sector": ["Technology", "Technology"],
    })
    result = build_security_master(frame)
    assert len(result) == 1
    assert result.loc[0, "ticker"] == "ABC"
    assert result.loc[0, "currency"] == "USD"


def test_security_master_rejects_conflicting_attributes():
    frame = pd.DataFrame({"ticker": ["ABC", "abc"], "currency": ["USD", "INR"]})
    with pytest.raises(ValueError, match="conflicting"):
        build_security_master(frame)


def test_compute_returns_sorts_by_security_and_does_not_fill_missing_sessions():
    frame = pd.DataFrame({
        "ticker": ["ABC", "ABC", "XYZ"],
        "date": ["2026-01-05", "2026-01-02", "2026-01-05"],
        "close": [110.0, 100.0, 50.0],
    })
    result = compute_returns(frame)
    assert result.loc[0, "ticker"] == "ABC"
    assert pd.isna(result.loc[0, "return"])
    assert result.loc[1, "return"] == pytest.approx(0.1)
    assert pd.isna(result.loc[2, "return"])


def test_compute_log_returns_and_rejects_duplicate_observations():
    frame = pd.DataFrame({"ticker": ["ABC", "ABC"], "date": ["2026-01-02", "2026-01-05"], "close": [100.0, 110.0]})
    result = compute_returns(frame, method="log")
    assert result.loc[1, "return"] == pytest.approx(__import__("math").log(1.1))
    duplicate = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate"):
        compute_returns(duplicate)


def test_fundamentals_filter_uses_public_availability_date():
    frame = pd.DataFrame({
        "ticker": ["ABC", "ABC"],
        "period_end": ["2025-12-31", "2026-03-31"],
        "available_date": ["2026-02-15", "2026-05-10"],
        "revenue": [100.0, 120.0],
    })
    result = filter_fundamentals_as_of(frame, "2026-04-01")
    assert result["revenue"].tolist() == [100.0]
    assert len(frame) == 2


def test_fundamentals_require_publication_date_to_prevent_lookahead():
    with pytest.raises(ValueError, match="Point-in-time"):
        filter_fundamentals_as_of(pd.DataFrame({"ticker": ["ABC"], "period_end": ["2025-12-31"]}), "2026-01-01")


def test_currency_conversion_uses_exact_date_direct_and_inverse_rates():
    frame = pd.DataFrame({
        "ticker": ["ABC", "XYZ"],
        "date": ["2026-01-02", "2026-01-02"],
        "currency": ["EUR", "USD"],
        "close": [10.0, 20.0],
    })
    fx = pd.DataFrame({
        "base_currency": ["EUR"],
        "quote_currency": ["USD"],
        "date": ["2026-01-02"],
        "rate": [1.1],
    })
    result = convert_currency(frame, fx, target="USD")
    assert result["close"].tolist() == pytest.approx([11.0, 20.0])
    assert result["currency"].tolist() == ["USD", "USD"]


def test_currency_conversion_does_not_forward_fill_missing_fx():
    frame = pd.DataFrame({"currency": ["EUR"], "date": ["2026-01-05"], "close": [10.0]})
    fx = pd.DataFrame({"base_currency": ["EUR"], "quote_currency": ["USD"], "date": ["2026-01-02"], "rate": [1.1]})
    with pytest.raises(ValueError, match="exact-date FX"):
        convert_currency(frame, fx, target="USD")
