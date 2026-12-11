"""Local finance data-health API routes."""
from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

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


@router.post("/validate")
def validate_finance_dataset(payload: FinanceValidationRequest) -> dict[str, Any]:
    """Validate caller-supplied rows; data stays within the local API process."""
    if not payload.records:
        raise HTTPException(status_code=422, detail="Provide at least one data row.")
    columns = set().union(*(record.keys() for record in payload.records))
    if len(columns) > 250:
        raise HTTPException(status_code=422, detail="Finance validation is limited to 250 columns.")
    frame = pd.DataFrame.from_records(payload.records)
    is_market_data = {"ticker", "date", "close"}.issubset(frame.columns)
    if not is_market_data:
        return {
            "schema_version": "1.0",
            "applicable": False,
            "message": "Market-data checks require ticker, date and close columns.",
            "dataset": {"rows": int(len(frame)), "columns": int(len(frame.columns))},
        }

    result: dict[str, Any] = {
        "schema_version": "1.0",
        "applicable": True,
        "dataset": {"rows": int(len(frame)), "columns": int(len(frame.columns))},
        "market_data": validate_market_data(frame),
        "stale_prices": detect_stale_prices(frame, payload.max_stale_days),
    }
    if payload.calendar is not None:
        result["trading_calendar"] = check_trading_calendar(frame, payload.calendar)
    return_column = "returns" if "returns" in frame.columns else "return" if "return" in frame.columns else None
    if return_column:
        result["return_checks"] = validate_returns(frame[return_column])
    return result
