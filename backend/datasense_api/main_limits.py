"""Shared resource limits for local workbook endpoints."""
import os

MAX_UPLOAD_BYTES = int(
    os.environ.get("DATASENSE_MAX_UPLOAD_BYTES", str(30 * 1024 * 1024))
)
