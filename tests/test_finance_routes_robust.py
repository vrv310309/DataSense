from __future__ import annotations

from backend.datasense_api.finance_routes import FinanceValidationRequest, validate_finance_dataset


def run(records, **kw):
    return validate_finance_dataset(FinanceValidationRequest(records=records, **kw))


def test_capitalised_excel_headers_and_serial_dates_are_recognised():
    # App.jsx reads xlsx dates as Excel serial numbers and keeps the sheet's own headers.
    result = run([
        {"Ticker": "ABC", "Trade Date": 46023, "Close Price": 10.0},
        {"Ticker": "ABC", "Trade Date": 46024, "Close Price": 10.5},
        {"Ticker": "ABC", "Trade Date": 46027, "Close Price": 10.7},
    ])
    assert result["applicable"] is True
    assert result["market_data"]["valid"] is True
    assert result["market_data"]["metrics"]["date_min"] == "2026-01-01"
    assert not any(i["code"] == "duplicate_ticker_date" for i in result["market_data"]["issues"])
    assert result["column_mapping"]["Close Price"] == "close"


def test_ambiguous_text_dates_are_reported_and_not_guessed():
    result = run([
        {"ticker": "ABC", "date": "02/01/2026", "close": 10.0},
        {"ticker": "ABC", "date": "03/01/2026", "close": 10.5},
    ])
    assert [n["code"] for n in result["date_notes"]] == ["date_order_ambiguous"]
    assert any(i["code"] == "invalid_date" for i in result["market_data"]["issues"])
    resolved = run([
        {"ticker": "ABC", "date": "02/01/2026", "close": 10.0},
        {"ticker": "ABC", "date": "03/01/2026", "close": 10.5},
    ], date_order="dmy")
    assert resolved["market_data"]["valid"] is True


def test_date1904_workbooks_are_supported():
    result = run([{"ticker": "ABC", "date": 46023 - 1462, "close": 10.0}], date1904=True)
    assert result["market_data"]["metrics"]["date_min"] == "2026-01-01"
