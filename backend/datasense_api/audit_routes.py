"""Read-only formula audit and dependency trace API routes."""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from .formula_audit import FormulaAuditError, audit_workbook, trace_cell
from .main_limits import MAX_UPLOAD_BYTES

logger = logging.getLogger("datasense.api.audit")
router = APIRouter(prefix="/api/workbooks", tags=["formula-audit"])


async def _read(file: UploadFile) -> tuple[str, bytes]:
    name = file.filename or "workbook.xlsx"
    try:
        content = await file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        await file.close()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the local audit limit of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )
    return name, content


@router.post("/audit")
async def audit_uploaded_workbook(file: UploadFile = File(...)) -> dict[str, object]:
    """Read-only formula audit. Never modifies or recalculates the workbook."""
    name, content = await _read(file)
    try:
        return audit_workbook(name, content)
    except FormulaAuditError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected formula audit failure")
        raise HTTPException(
            status_code=422,
            detail="The workbook could not be audited. Check that it is a valid, supported file.",
        ) from exc


@router.post("/trace")
async def trace_workbook_cell(
    file: UploadFile = File(...),
    sheet: str = Form(...),
    cell: str = Form(...),
    depth: int = Form(2),
) -> dict[str, object]:
    """Return precedents and dependents for one cell without evaluating formulas."""
    name, content = await _read(file)
    try:
        return trace_cell(name, content, sheet, cell, depth)
    except FormulaAuditError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected formula trace failure")
        raise HTTPException(status_code=422, detail="The cell could not be traced.") from exc
