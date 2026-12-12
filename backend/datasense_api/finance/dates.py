"""Calendar-date coercion for financial datasets.

Why this exists: ``pd.to_datetime(values, utc=True)`` silently mis-reads data that
real workbooks contain:

* Excel serial numbers (46023 -> 1970-01-01, because numbers are read as nanoseconds).
* ISO timestamps with an offset (``2026-01-02T00:00:00+05:30`` -> 2026-01-01 after UTC conversion).
* Mixed formats in one column (everything after the first row becomes NaT).
* ``02/01/2026`` (day-first or month-first?), which pandas resolves without telling anyone.

Rules implemented here: a date is the calendar date *as written* (no timezone shift);
numeric Excel serials are converted explicitly; day/month order is inferred only from
unambiguous evidence in the same column and otherwise reported, never guessed.
"""
from __future__ import annotations

import datetime as _dt
import re
from typing import Any

import numpy as np
import pandas as pd
from pandas.api import types as pdt

_MAX_SERIAL = 2_958_465  # 31 Dec 9999
_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[T\s].*)?$")
_NUMERIC = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2}|\d{4})$")


def _is_number(value: Any) -> bool:
    return (isinstance(value, (int, float, np.integer, np.floating))
            and not isinstance(value, (bool, np.bool_)) and not pd.isna(value))


def _is_datetime_obj(value: Any) -> bool:
    return isinstance(value, (pd.Timestamp, _dt.datetime, _dt.date, np.datetime64)) and not pd.isna(value)


def _naive_timestamp(value: Any) -> pd.Timestamp:
    ts = pd.Timestamp(value)
    return ts.tz_localize(None) if ts.tzinfo is not None else ts


def parse_calendar_dates(values: Any, *, date1904: bool = False, date_order: str = "auto") -> tuple[pd.Series, list[dict[str, Any]]]:
    """Return (midnight datetime64 Series with the input's index, notes).

    ``date_order``: "auto" (infer from unambiguous rows), "dmy" or "mdy".
    Unparseable or ambiguous values become NaT; ``notes`` explains ambiguity.
    """
    if date_order not in {"auto", "dmy", "mdy"}:
        raise ValueError("date_order must be 'auto', 'dmy' or 'mdy'.")
    series = values if isinstance(values, pd.Series) else pd.Series(values)
    notes: list[dict[str, Any]] = []

    if pdt.is_datetime64_any_dtype(series):
        out = series.dt.tz_localize(None) if getattr(series.dt, "tz", None) is not None else series
        return out.dt.normalize().astype("datetime64[ns]"), notes

    obj = series.astype(object)
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    # 1. Excel serial numbers
    num_mask = obj.map(_is_number).astype(bool)
    if num_mask.any():
        nums = pd.to_numeric(obj[num_mask]).astype(float)
        ok = nums.between(1, _MAX_SERIAL)
        if ok.any():
            conv = pd.to_datetime(np.floor(nums[ok]), unit="D", origin="1904-01-01" if date1904 else "1899-12-30")
            out.loc[conv.index] = conv.astype("datetime64[ns]")

    # 2. datetime / date objects (wall-clock date, timezone dropped without shifting)
    dt_mask = obj.map(_is_datetime_obj).astype(bool)
    if dt_mask.any():
        conv = pd.Series([_naive_timestamp(v) for v in obj[dt_mask]], index=obj[dt_mask].index)
        out.loc[conv.index] = pd.to_datetime(conv).astype("datetime64[ns]")

    # 3. strings
    str_mask = obj.map(lambda v: isinstance(v, str)).astype(bool)
    if str_mask.any():
        text = obj[str_mask].str.strip()
        iso = text.str.extract(_ISO)
        iso_hit = iso[0].notna()
        if iso_hit.any():
            built = iso.loc[iso_hit, 0] + "-" + iso.loc[iso_hit, 1] + "-" + iso.loc[iso_hit, 2]
            conv = pd.to_datetime(built, format="%Y-%m-%d", errors="coerce")
            out.loc[conv.index] = conv.astype("datetime64[ns]")
        rest = text[~iso_hit]
        num = rest.str.extract(_NUMERIC)
        num_hit = num[0].notna()
        if num_hit.any():
            a = num.loc[num_hit, 0].astype(int)
            b = num.loc[num_hit, 1].astype(int)
            y = num.loc[num_hit, 2].astype(int)
            y = y.where(y >= 100, np.where(y >= 69, 1900 + y, 2000 + y))
            order = date_order
            if order == "auto":
                dmy_evidence = bool((a > 12).any())
                mdy_evidence = bool((b > 12).any())
                if dmy_evidence and not mdy_evidence:
                    order = "dmy"
                elif mdy_evidence and not dmy_evidence:
                    order = "mdy"
                elif dmy_evidence and mdy_evidence:
                    notes.append({"code": "date_order_conflict", "severity": "warning",
                                  "message": "This date column mixes day-first and month-first values; affected rows are not parsed.",
                                  "rows": [int(i) for i in np.flatnonzero(num_hit.reindex(series.index, fill_value=False))][:100]})
                    order = None
                else:
                    notes.append({"code": "date_order_ambiguous", "severity": "warning",
                                  "message": "Dates like 02/01/2026 could be day-first or month-first and nothing in the column settles it. They were not parsed; choose a date order.",
                                  "rows": [int(i) for i in np.flatnonzero(num_hit.reindex(series.index, fill_value=False))][:100]})
                    order = None
                if order:
                    notes.append({"code": "date_order_inferred", "severity": "info",
                                  "message": "Dates were read " + ("day-first" if order == "dmy" else "month-first") + " because other rows in the column rule out the alternative.",
                                  "order": order})
            if order:
                day, month = (a, b) if order == "dmy" else (b, a)
                frame = pd.DataFrame({"year": y, "month": month, "day": day})
                out.loc[frame.index] = pd.to_datetime(frame, errors="coerce").astype("datetime64[ns]")
        other = rest[~num_hit]
        if len(other):
            conv = pd.to_datetime(other, errors="coerce", format="mixed", utc=True).dt.tz_localize(None)
            out.loc[conv.index] = conv.astype("datetime64[ns]")

    return out.dt.normalize(), notes


def to_calendar_dates(values: Any, *, date1904: bool = False, date_order: str = "auto") -> pd.Series:
    """Series-only convenience wrapper used by the validation functions."""
    return parse_calendar_dates(values, date1904=date1904, date_order=date_order)[0]
