"""Loopback-only FastAPI entry point for DataSense."""
from __future__ import annotations

import os
import logging

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .workbooks import WorkbookInspectionError, inspect_workbook

logger = logging.getLogger("datasense.api")
MAX_UPLOAD_BYTES = int(os.environ.get("DATASENSE_MAX_UPLOAD_BYTES", str(30 * 1024 * 1024)))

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


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "service": "datasense-local-api",
        "version": app.version,
        "capabilities": ["csv-inspection", "excel-sheet-inventory", "formula-inventory"],
        "max_upload_bytes": MAX_UPLOAD_BYTES,
    }


@app.post("/api/workbooks/inspect")
async def inspect_uploaded_workbook(file: UploadFile = File(...)) -> dict[str, object]:
    filename = file.filename or "upload"
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    await file.close()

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

# workbook export endpoint follows
