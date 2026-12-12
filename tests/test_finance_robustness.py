"""Regression tests for bugs found while reviewing PR #12 (see AUDIT notes)."""
from __future__ import annotations

import pandas as pd
import pytest

from backend.datasense_api.finance.columns import normalize_columns
from backend.datasense_api.finance.dates import parse_calendar_dates, to_calendar_dates
from backend.datasense_api.finance.validation import detect_stale_prices


def days(values, **kw):
    return [None if pd.isna(v) else v.date().isoformat() for v in to_calendar_dates(pd.Series(values), **kw)]


def test_excel_serial_numbers_are_dates_not_1970():
    assert days([46023, 46024, 46027.75]) == ["2026-01-01", "2026-01-02", "2026-01-05"]


def test_excel_1904_date_system():
    # 1904 serials are 1462 days smaller than the same date in the 1900 system.
    assert days([46023 - 1462], date1904=True) == ["2026-01-01"]


def test_iso_timestamps_keep_the_calendar_date_as_written():
    values = ["2026-01-02T00:00:00+05:30", "2026-01-02T00:00:00.000Z", "2026-01-02 09:30:00", "2026-01-02"]
    assert days(values) == ["2026-01-02"] * 4


def test_mixed_formats_in_one_column_do_not_turn_into_nat():
    assert days(["2026-01-02", 46024, "3 Jan 2026"]) == ["2026-01-02", "2026-01-02", "2026-01-03"]


def test_datetime_objects_and_tz_aware_timestamps():
    ts = pd.Timestamp("2026-01-02 00:00", tz="Asia/Kolkata")
    assert days([ts, pd.Timestamp("2026-01-05")]) == ["2026-01-02", "2026-01-05"]
    assert days(pd.to_datetime(["2026-01-02", "2026-01-05"]).tz_localize("Asia/Kolkata")) == ["2026-01-02", "2026-01-05"]


def test_day_first_is_inferred_only_from_unambiguous_rows():
    dates, notes = parse_calendar_dates(pd.Series(["02/01/2026", "13/01/2026"]))
    assert [d.date().isoformat() for d in dates] == ["2026-01-02", "2026-01-13"]
    assert any(n["code"] == "date_order_inferred" and n["order"] == "dmy" for n in notes)


def test_month_first_is_inferred_the_same_way():
    dates, notes = parse_calendar_dates(pd.Series(["02/01/2026", "01/13/2026"]))
    assert [d.date().isoformat() for d in dates] == ["2026-02-01", "2026-01-13"]


def test_ambiguous_dates_are_reported_not_guessed():
    dates, notes = parse_calendar_dates(pd.Series(["02/01/2026", "03/04/2026"]))
    assert dates.isna().all()
    assert [n["code"] for n in notes] == ["date_order_ambiguous"]
    # an explicit choice resolves it
    resolved, _ = parse_calendar_dates(pd.Series(["02/01/2026"]), date_order="dmy")
    assert resolved.iloc[0].date().isoformat() == "2026-01-02"


def test_garbage_and_missing_become_nat_and_keep_the_index():
    s = pd.Series(["not a date", None, "", 0, True], index=[10, 11, 12, 13, 14])
    out = to_calendar_dates(s)
    assert out.isna().all() and list(out.index) == [10, 11, 12, 13, 14]


def test_stale_detector_ignores_two_consecutive_trading_days():
    friday_monday = pd.DataFrame({"ticker": ["ABC", "ABC"], "date": ["2026-01-02", "2026-01-05"], "close": [10.0, 10.0]})
    assert detect_stale_prices(friday_monday)["stale_price_runs"] == []


def test_stale_detector_still_flags_a_real_run():
    frame = pd.DataFrame({"ticker": ["ABC"] * 4, "date": pd.date_range("2026-01-01", periods=4, freq="D"), "close": [10.0] * 4})
    runs = detect_stale_prices(frame, max_stale_days=3)["stale_price_runs"]
    assert len(runs) == 1 and runs[0]["unchanged_observations"] == 4


def test_stale_detector_works_on_excel_serial_dates():
    frame = pd.DataFrame({"ticker": ["ABC"] * 4, "date": [46023, 46024, 46025, 46026], "close": [10.0] * 4})
    assert detect_stale_prices(frame)["stale_price_runs"][0]["start_date"] == "2026-01-01"


def test_header_normalisation_recognises_real_world_headers():
    frame = pd.DataFrame(columns=["Ticker", " Trade Date ", "Close Price", "Adj. Close", "VOLUME", "Notes"])
    renamed, mapping = normalize_columns(frame)
    assert list(renamed.columns) == ["ticker", "date", "close", "adjusted_close", "volume", "Notes"]
    assert mapping["Ticker"] == "ticker"


def test_header_normalisation_never_creates_duplicate_columns():
    renamed, _ = normalize_columns(pd.DataFrame(columns=["Close", "Close Price", "close"]))
    assert list(renamed.columns).count("close") == 1


def test_invalid_date_order_is_rejected():
    with pytest.raises(ValueError):
        parse_calendar_dates(pd.Series(["2026-01-02"]), date_order="ymd")
