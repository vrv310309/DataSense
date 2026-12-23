"""Read-only workbook inspection primitives.

The inspector streams worksheet rows in read-only mode. It never writes the
uploaded workbook and deliberately does not claim to calculate Excel formulas.
"""
from __future__ import annotations

import csv
import io
import zipfile
from pathlib import PurePath
from typing import Any

from openpyxl import load_workbook

EXCEL_EXTENSIONS = {".xlsx", ".xlsm", ".xltx", ".xltm"}
CSV_EXTENSIONS = {".csv"}
MAX_FORMULA_SCAN_CELLS = 2_000_000
MAX_FORMULA_SAMPLES = 100
# Archive-expansion limits, matching formula_audit._validate_archive so the
# inspector cannot be used to bypass them with a zip bomb.
MAX_ARCHIVE_ENTRIES = 10_000
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
MAX_ARCHIVE_MEMBER_BYTES = 100 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200


class WorkbookInspectionError(ValueError):
    """Raised when an uploaded file cannot be inspected safely."""


def inspect_workbook(filename: str, content: bytes) -> dict[str, Any]:
    """Inspect a CSV or modern Excel workbook without modifying it."""
    clean_name = PurePath(filename or "upload").name
    suffix = PurePath(clean_name).suffix.lower()

    if not content:
        raise WorkbookInspectionError("The uploaded file is empty.")
    if suffix in CSV_EXTENSIONS:
        return _inspect_csv(clean_name, content)
    if suffix in EXCEL_EXTENSIONS:
        return _inspect_excel(clean_name, suffix, content)
    if suffix == ".xls":
        raise WorkbookInspectionError(
            "Legacy .xls files are not supported by the local workbook inspector yet. "
            "Save the workbook as .xlsx and upload it again."
        )
    raise WorkbookInspectionError(
        "Unsupported file type. Upload CSV, XLSX, XLSM, XLTX or XLTM."
    )


def _inspect_csv(filename: str, content: bytes) -> dict[str, Any]:
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text, newline=""))
    headers = next(reader, [])
    rows = sum(1 for row in reader if row)
    return {
        "schema_version": "1.0",
        "file": {
            "name": filename,
            "size_bytes": len(content),
            "format": "csv",
        },
        "workbook": None,
        "dataset": {
            "rows": rows,
            "columns": len(headers),
            "column_names": [str(value) for value in headers[:500]],
        },
        "formula_scan": {
            "formula_count": 0,
            "error_cell_count": 0,
            "cells_scanned": 0,
            "complete": True,
            "samples": [],
        },
        "warnings": ["CSV files do not contain worksheet formulas or workbook structure."],
    }


def _validate_archive(content: bytes) -> None:
    """Reject zip bombs from the central directory, before openpyxl parses."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            members = archive.infolist()
            if len(members) > MAX_ARCHIVE_ENTRIES:
                raise WorkbookInspectionError("Workbook archive contains too many files to inspect safely.")
            total = 0
            for item in members:
                if item.is_dir():
                    continue
                total += item.file_size
                if item.file_size > MAX_ARCHIVE_MEMBER_BYTES:
                    raise WorkbookInspectionError("A workbook component is too large to inspect safely.")
                if item.file_size > 1_000_000 and item.file_size / max(item.compress_size, 1) > MAX_COMPRESSION_RATIO:
                    raise WorkbookInspectionError("Workbook archive has an unsafe compression ratio.")
                if total > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                    raise WorkbookInspectionError("Workbook expands beyond the local inspection size limit.")
    except WorkbookInspectionError:
        raise
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise WorkbookInspectionError(
            "This file is not a valid modern Excel workbook or is damaged."
        ) from exc


def _inspect_excel(filename: str, suffix: str, content: bytes) -> dict[str, Any]:
    stream = io.BytesIO(content)
    if not zipfile.is_zipfile(stream):
        raise WorkbookInspectionError(
            "This file is not a valid modern Excel workbook or is damaged."
        )
    stream.seek(0)
    _validate_archive(content)

    try:
        workbook = load_workbook(
            stream,
            read_only=True,
            data_only=False,
            keep_links=True,
            keep_vba=suffix == ".xlsm",
        )
    except Exception as exc:
        raise WorkbookInspectionError(
            "Excel could not open this workbook. It may be damaged or use an unsupported feature."
        ) from exc

    formulas = 0
    error_cells = 0
    cells_scanned = 0
    complete = True
    formula_samples: list[dict[str, str]] = []
    sheets: list[dict[str, Any]] = []

    try:
        for sheet in workbook.worksheets:
            row_count = int(sheet.max_row or 0)
            column_count = int(sheet.max_column or 0)
            sheets.append(
                {
                    "name": sheet.title,
                    "state": sheet.sheet_state,
                    "rows": row_count,
                    "columns": column_count,
                    "dimension": sheet.calculate_dimension(),
                }
            )

            for row in sheet.iter_rows():
                for cell in row:
                    if cells_scanned >= MAX_FORMULA_SCAN_CELLS:
                        complete = False
                        break
                    cells_scanned += 1
                    if cell.data_type == "f":
                        formulas += 1
                        if len(formula_samples) < MAX_FORMULA_SAMPLES:
                            formula_samples.append(
                                {
                                    "sheet": sheet.title,
                                    "cell": cell.coordinate,
                                    "formula": str(cell.value),
                                }
                            )
                    elif cell.data_type == "e":
                        error_cells += 1
                if not complete:
                    break
            if not complete:
                break

        named_ranges = list(workbook.defined_names.keys())
        calculation = getattr(workbook, "calculation", None)
        calculation_mode = getattr(calculation, "calcMode", None) or "unspecified"
        external_links = len(getattr(workbook, "_external_links", []) or [])
        dataset_rows = sum(item["rows"] for item in sheets)
        dataset_columns = max((item["columns"] for item in sheets), default=0)
        result = {
            "schema_version": "1.0",
            "file": {
                "name": filename,
                "size_bytes": len(content),
                "format": suffix.lstrip("."),
            },
            "workbook": {
                "sheet_count": len(sheets),
                "visible_sheet_count": sum(item["state"] == "visible" for item in sheets),
                "hidden_sheet_count": sum(item["state"] != "visible" for item in sheets),
                "sheets": sheets,
                "defined_name_count": len(named_ranges),
                "defined_names": named_ranges[:100],
                "external_link_count": external_links,
                "calculation_mode": calculation_mode,
            },
            "dataset": {
                "rows_across_sheets": dataset_rows,
                "maximum_columns_in_a_sheet": dataset_columns,
            },
            "formula_scan": {
                "formula_count": formulas,
                "error_cell_count": error_cells,
                "cells_scanned": cells_scanned,
                "cell_limit": MAX_FORMULA_SCAN_CELLS,
                "complete": complete,
                "samples": formula_samples,
            },
            "warnings": [
                "Formula cells are inventoried, not recalculated. Cached formula results may be stale or unavailable."
            ],
        }
        if not complete:
            result["warnings"].append(
                f"Formula scanning stopped at the safety limit of {MAX_FORMULA_SCAN_CELLS:,} cells. "
                "Counts and samples are partial."
            )
        if external_links:
            result["warnings"].append(
                "This workbook contains external links. Their targets were not accessed."
            )
        return result
    finally:
        workbook.close()
