"""Local finance data-health API routes."""
from __future__ import annotations

from typing import Any, Literal

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .finance.columns import normalize_columns
from .finance.dates import parse_calendar_dates
from .finance.validation import (
    check_trading_calendar,
    detect_stale_prices,
    validate_market_data,
    validate_returns,
)

router = APIRouter(prefix="/api/finance", tags=["finance-data-health"])


class FinanceValidationRequest(BaseModel):
    records: list[dict[str, Any]] = Field(min_length=1, max_length=50_000)
    calendar: list[str] | None = Field(default=None, max_length=10_000)
    max_stale_days: int = Field(default=3, ge=1, le=365)
    date1904: bool = False                                   # workbook uses the 1904 date system
    date_order: Literal["auto", "dmy", "mdy"] = "auto"       # how to read 02/01/2026-style dates


@router.post("/validate")
def validate_finance_dataset(payload: FinanceValidationRequest) -> dict[str, Any]:
    """Validate caller-supplied rows; data stays within the local API process."""
    if not payload.records:
        raise HTTPException(status_code=422, detail="Provide at least one data row.")
    columns = set().union(*(record.keys() for record in payload.records))
    if len(columns) > 250:
        raise HTTPException(status_code=422, detail="Finance validation is limited to 250 columns.")
    frame, mapping = normalize_columns(pd.DataFrame.from_records(payload.records))
    is_market_data = {"ticker", "date", "close"}.issubset(frame.columns)
    if not is_market_data:
        return {
            "schema_version": "1.1",
            "applicable": False,
            "message": "Market-data checks require ticker, date and close columns.",
            "dataset": {"rows": int(len(frame)), "columns": int(len(frame.columns))},
        }

    # Excel serials, offset timestamps and mixed formats are resolved once, here,
    # so every check below sees the same calendar dates. Ambiguity is reported.
    dates, date_notes = parse_calendar_dates(frame["date"], date1904=payload.date1904, date_order=payload.date_order)
    frame = frame.assign(date=dates)

    result: dict[str, Any] = {
        "schema_version": "1.1",
        "applicable": True,
        "dataset": {"rows": int(len(frame)), "columns": int(len(frame.columns))},
        "column_mapping": mapping,
        "date_notes": date_notes,
        "market_data": validate_market_data(frame),
        "stale_prices": detect_stale_prices(frame, payload.max_stale_days),
    }
    if payload.calendar is not None:
        try:
            result["trading_calendar"] = check_trading_calendar(
                frame,
                payload.calendar,
                date1904=payload.date1904,
                date_order=payload.date_order,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    return_column = "returns" if "returns" in frame.columns else "return" if "return" in frame.columns else None
    if return_column:
        result["return_checks"] = validate_returns(frame[return_column])
    return result
