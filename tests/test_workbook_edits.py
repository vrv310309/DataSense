from __future__ import annotations

from io import BytesIO
import zipfile

import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill

from backend.datasense_api.workbook_edits import WorkbookEditError, apply_workbook_edits


def make_workbook() -> bytes:
    workbook = Workbook()
    model = workbook.active
    model.title = "Model"
    model["A1"] = "Revenue"
    model["B1"] = "Cost"
    model["A2"] = 120
    model["B2"] = 45
    model["C2"] = "=SUM(A2:B2)"
    model["A2"].fill = PatternFill(fill_type="solid", fgColor="DDE8E2")
    hidden = workbook.create_sheet("Hidden inputs")
    hidden.sheet_state = "hidden"
    hidden["A1"] = "Tax rate"
    hidden["B1"] = 0.25
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def test_edits_values_and_preserves_formulas_styles_and_other_package_parts() -> None:
    original = make_workbook()
    # Include ignorable extension namespaces, which must survive worksheet edits.
    package = BytesIO()
    with zipfile.ZipFile(BytesIO(original), "r") as source, zipfile.ZipFile(package, "w") as target:
        for info in source.infolist():
            payload = source.read(info.filename)
            if info.filename == "xl/worksheets/sheet1.xml":
                xml = payload.decode("utf-8")
                xml = xml.replace(
                    "<worksheet ",
                    '<worksheet xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
                    'xmlns:x14ac="http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac" '
                    'mc:Ignorable="x14ac" ',
                    1,
                )
                payload = xml.encode("utf-8")
            target.writestr(info, payload)
    original = package.getvalue()
    with zipfile.ZipFile(BytesIO(original)) as source:
        original_names = source.namelist()
        original_parts = {name: source.read(name) for name in original_names}

    edited = apply_workbook_edits(
        "financial model.xlsx",
        original,
        [
            {"sheet": "Model", "cell": "A2", "value": 150},
            {"sheet": "Model", "cell": "B2", "value": "  reviewed  "},
            {"sheet": "Hidden inputs", "cell": "B1", "value": 0.3},
            {"sheet": "Model", "cell": "D2", "value": "New input"},
            {"sheet": "Model", "cell": "A4", "value": 999},
        ],
    )

    with zipfile.ZipFile(BytesIO(edited)) as result:
        assert result.namelist() == original_names
        for name in original_names:
            if name not in {"xl/workbook.xml", "xl/worksheets/sheet1.xml", "xl/worksheets/sheet2.xml"}:
                assert result.read(name) == original_parts[name]
        worksheet_xml = result.read("xl/worksheets/sheet1.xml").decode("utf-8")
        assert 'mc:Ignorable="x14ac"' in worksheet_xml
        workbook_xml = result.read("xl/workbook.xml").decode("utf-8")
        assert 'fullCalcOnLoad="1"' in workbook_xml
        assert 'forceFullCalc="1"' in workbook_xml

    workbook = load_workbook(BytesIO(edited), data_only=False)
    assert workbook["Model"]["A2"].value == 150
    assert workbook["Model"]["B2"].value == "  reviewed  "
    assert workbook["Model"]["C2"].value == "=SUM(A2:B2)"
    assert workbook["Model"]["D2"].value == "New input"
    assert workbook["Model"]["A4"].value == 999
    assert workbook["Model"]["A2"].fill.fgColor.rgb.endswith("DDE8E2")
    assert workbook["Hidden inputs"].sheet_state == "hidden"
    assert workbook["Hidden inputs"]["B1"].value == 0.3
    workbook.close()

    # The user-uploaded byte sequence remains independent and untouched.
    original_book = load_workbook(BytesIO(original), data_only=False)
    assert original_book["Model"]["A2"].value == 120
    original_book.close()


def test_preserves_macro_binary_package_entry() -> None:
    source = BytesIO(make_workbook())
    with zipfile.ZipFile(source, "a") as archive:
        archive.writestr("xl/vbaProject.bin", b"test-vba-binary-payload")
    original = source.getvalue()

    edited = apply_workbook_edits(
        "financial-model.xlsm",
        original,
        [{"sheet": "Model", "cell": "A2", "value": 999}],
    )

    with zipfile.ZipFile(BytesIO(edited)) as archive:
        assert archive.read("xl/vbaProject.bin") == b"test-vba-binary-payload"


def test_formula_cells_cannot_be_overwritten() -> None:
    original = make_workbook()
    with pytest.raises(WorkbookEditError, match="Formula cell Model!C2 is protected"):
        apply_workbook_edits(
            "financial-model.xlsx",
            original,
            [{"sheet": "Model", "cell": "C2", "value": 999}],
        )


@pytest.mark.parametrize(
    "change",
    [
        {"sheet": "Missing", "cell": "A1", "value": 1},
        {"sheet": "Model", "cell": "A0", "value": 1},
        {"sheet": "Model", "cell": "XFE1", "value": 1},
        {"sheet": "Model", "cell": "A2", "value": float("inf")},
    ],
)
def test_rejects_invalid_change_payloads(change: dict) -> None:
    with pytest.raises(WorkbookEditError):
        apply_workbook_edits("financial-model.xlsx", make_workbook(), [change])


def test_rejects_duplicate_cell_changes() -> None:
    with pytest.raises(WorkbookEditError, match="appears more than once"):
        apply_workbook_edits(
            "financial-model.xlsx",
            make_workbook(),
            [
                {"sheet": "Model", "cell": "A2", "value": 1},
                {"sheet": "Model", "cell": "A2", "value": 2},
            ],
        )


def test_unsupported_legacy_xls_is_rejected() -> None:
    with pytest.raises(WorkbookEditError, match="supports XLSX, XLSM, XLTX and XLTM"):
        apply_workbook_edits("legacy.xls", b"not an xlsx", [])


def test_protects_array_formula_ranges_and_merged_cell_interiors() -> None:
    workbook = load_workbook(BytesIO(make_workbook()))
    workbook["Model"].merge_cells("D4:E4")
    output = BytesIO()
    workbook.save(output)
    workbook.close()

    package = BytesIO()
    with zipfile.ZipFile(BytesIO(output.getvalue()), "r") as source, zipfile.ZipFile(package, "w") as target:
        for info in source.infolist():
            payload = source.read(info.filename)
            if info.filename == "xl/worksheets/sheet1.xml":
                xml = payload.decode("utf-8")
                xml = xml.replace(
                    "<f>SUM(A2:B2)</f>",
                    '<f t="array" ref="C2:C3">SUM(A2:B2)</f>',
                    1,
                )
                payload = xml.encode("utf-8")
            target.writestr(info, payload)
    content = package.getvalue()

    with pytest.raises(WorkbookEditError, match="array/shared formula range"):
        apply_workbook_edits(
            "financial-model.xlsx",
            content,
            [{"sheet": "Model", "cell": "C3", "value": 7}],
        )

    with pytest.raises(WorkbookEditError, match="part of a merged range"):
        apply_workbook_edits(
            "financial-model.xlsx",
            content,
            [{"sheet": "Model", "cell": "E4", "value": "Merged interior"}],
        )
