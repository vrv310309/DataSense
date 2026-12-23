"""Loopback-only FastAPI entry point for DataSense."""
from __future__ import annotations

import logging
import json
from io import BytesIO
from pathlib import PurePath
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from .workbooks import WorkbookInspectionError, inspect_workbook
from .workbook_edits import WorkbookEditError, apply_workbook_edits
from .main_limits import MAX_UPLOAD_BYTES
from .audit_routes import router as audit_router
from .finance_routes import router as finance_router

logger = logging.getLogger("datasense.api")

app = FastAPI(
    title="DataSense Local API",
    version="0.1.0",
    description="Local-only workbook inspection services.",
    docs_url="/api/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(audit_router)
app.include_router(finance_router)


@app.get("/")
def root() -> dict[str, str]:
    """Give users a useful response when they open the API port directly."""
    return {
        "service": "DataSense Local API",
        "status": "ok",
        "health": "/api/health",
        "docs": "/api/docs",
    }


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "service": "datasense-local-api",
        "version": app.version,
        "capabilities": ["csv-inspection", "excel-sheet-inventory", "formula-inventory", "formula-safe-cell-edits", "xlsx-family-export", "formula-audit", "formula-trace", "finance-data-validation"],
        "max_upload_bytes": MAX_UPLOAD_BYTES,
    }


@app.post("/api/workbooks/inspect")
def inspect_uploaded_workbook(file: UploadFile = File(...)) -> dict[str, object]:
    # Plain def: FastAPI runs this in a threadpool, so synchronous workbook
    # parsing cannot stall the event loop (including /api/health).
    filename = file.filename or "upload"
    try:
        content = file.file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        file.file.close()

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the local inspection limit of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    try:
        return inspect_workbook(filename, content)
    except WorkbookInspectionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # Defensive boundary: do not leak internals to the browser.
        logger.exception("Unexpected workbook inspection failure")
        raise HTTPException(
            status_code=422,
            detail="The workbook could not be inspected. Check that it is a valid, supported file.",
        ) from exc

@app.post("/api/workbooks/export")
def export_edited_workbook(
    file: UploadFile = File(...),
    changes: str = Form("[]"),
) -> StreamingResponse:
    """Return a separate workbook copy with validated cell edits applied.

    Plain def for the same threadpool reason as the inspect route.
    """
    filename = file.filename or "workbook.xlsx"
    try:
        content = file.file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        file.file.close()

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the local export limit of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    try:
        parsed_changes = json.loads(changes)
    except (TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=422, detail="Cell changes must be valid JSON.") from exc

    try:
        exported = apply_workbook_edits(filename, content, parsed_changes)
    except WorkbookEditError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected workbook export failure")
        raise HTTPException(
            status_code=422,
            detail="The workbook could not be exported safely. The source file was not changed.",
        ) from exc

    safe_name = PurePath(filename).name
    suffix = PurePath(safe_name).suffix
    stem = safe_name[:-len(suffix)] if suffix else safe_name
    output_name = f"{stem}-edited{suffix}"
    ascii_name = output_name.encode("ascii", "ignore").decode("ascii").replace('"', "") or "workbook-edited.xlsx"
    content_type = {
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xlsm": "application/vnd.ms-excel.sheet.macroEnabled.12",
        ".xltx": "application/vnd.openxmlformats-officedocument.spreadsheetml.template",
        ".xltm": "application/vnd.ms-excel.template.macroEnabled.12",
    }.get(suffix.lower(), "application/octet-stream")
    headers = {
        "Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(output_name)}",
        "X-DataSense-Change-Count": str(len(parsed_changes)),
    }
    return StreamingResponse(
        BytesIO(exported),
        media_type=content_type,
        headers=headers,
    )
