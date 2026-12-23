from __future__ import annotations

from io import BytesIO

import pytest
from openpyxl import Workbook

from backend.datasense_api.workbooks import WorkbookInspectionError, inspect_workbook


def make_workbook() -> bytes:
    workbook = Workbook()
    model = workbook.active
    model.title = "Model"
    model["A1"] = "Revenue"
    model["B1"] = "Cost"
    model["A2"] = 120
    model["B2"] = 45
    model["A3"] = 180
    model["B3"] = 70
    model["C2"] = "=SUM(A2:A3)"
    model.row_dimensions[3].hidden = True
    hidden = workbook.create_sheet("Hidden inputs")
    hidden.sheet_state = "hidden"
    hidden["A1"] = "Tax rate"
    hidden["B1"] = 0.25

    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def test_inspects_all_excel_sheets_and_formula_inventory() -> None:
    result = inspect_workbook("financial-model.xlsx", make_workbook())

    assert result["file"]["format"] == "xlsx"
    assert result["workbook"]["sheet_count"] == 2
    assert result["workbook"]["visible_sheet_count"] == 1
    assert result["workbook"]["hidden_sheet_count"] == 1
    assert [sheet["name"] for sheet in result["workbook"]["sheets"]] == [
        "Model",
        "Hidden inputs",
    ]
    assert result["formula_scan"]["formula_count"] == 1
    assert result["formula_scan"]["samples"][0] == {
        "sheet": "Model",
        "cell": "C2",
        "formula": "=SUM(A2:A3)",
    }


def test_inspects_csv_shape_without_returning_rows() -> None:
    content = b"Ticker,Price,Volume\nAAA,10.5,100\nBBB,12.0,200\n"
    result = inspect_workbook("prices.csv", content)

    assert result["file"]["format"] == "csv"
    assert result["dataset"]["rows"] == 2
    assert result["dataset"]["columns"] == 3
    assert result["dataset"]["column_names"] == ["Ticker", "Price", "Volume"]
    assert result["workbook"] is None


@pytest.mark.parametrize("filename", ["old-model.xls", "notes.pdf", "unknown"])
def test_rejects_unsupported_formats(filename: str) -> None:
    with pytest.raises(WorkbookInspectionError):
        inspect_workbook(filename, b"not-empty")


def test_rejects_invalid_xlsx_container() -> None:
    with pytest.raises(WorkbookInspectionError, match="not a valid"):
        inspect_workbook("broken.xlsx", b"this is not a zip workbook")
