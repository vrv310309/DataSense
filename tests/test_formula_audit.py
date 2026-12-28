from __future__ import annotations

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from openpyxl import Workbook
from openpyxl.workbook.defined_name import DefinedName

from backend.datasense_api.formula_audit import (
    FormulaAuditError, FormulaCell, FormulaModel, Ref, _validate_archive,
    audit_workbook, trace_cell,
)


def workbook_bytes() -> bytes:
    wb = Workbook()
    assumptions = wb.active
    assumptions.title = "Assumptions"
    assumptions["B1"] = 0.05
    assumptions["B2"] = 0.25
    model = wb.create_sheet("Model")
    model["A1"] = 100
    model["B1"] = "=A1*(1+Assumptions!$B$1)"
    model["C1"] = "=B1*(1+Assumptions!$B$1)"
    model["D1"] = "=C1*(1+Assumptions!$B$2)"
    model["E1"] = "=D1*UnknownRate"
    model["F1"] = "=#REF!+1"
    model["G1"] = "=[1]Prices!A1*2"
    model["H1"] = "=OFFSET(A1,0,1)"
    model["I1"] = "=SUM(A1:D1)*TaxRate"
    model["A2"] = 1
    model["B2"] = "=A2+1"
    model["C2"] = "=B2+2"
    model["D2"] = "=C2+1"
    model["A3"] = 5
    model["B3"] = "=A3*2"
    model["C3"] = 55
    model["D3"] = "=C3*2"
    loop = wb.create_sheet("Loop")
    loop["A1"] = "=B1+1"
    loop["B1"] = "=A1+1"
    wb.defined_names["TaxRate"] = DefinedName("TaxRate", attr_text="Assumptions!$B$2")
    output = BytesIO()
    wb.save(output)
    wb.close()
    return output.getvalue()


def by_code(report, code):
    return [item for item in report["findings"] if item["code"] == code]


def test_audit_flags_formula_risks_without_recalculation():
    report = audit_workbook("model.xlsx", workbook_bytes())
    assert by_code(report, "unresolved_name")
    assert by_code(report, "broken_reference")
    assert by_code(report, "external_reference")
    assert by_code(report, "volatile_function")
    assert by_code(report, "circular_reference")
    assert report["calculation_state"]["recalculated"] is False
    assert report["summary"]["formula_count"] >= 8


def test_formula_pattern_and_hardcode_checks_identify_review_candidates():
    report = audit_workbook("model.xlsx", workbook_bytes())
    inconsistent = {(item["sheet"], item["cell"]) for item in by_code(report, "inconsistent_formula")}
    hardcoded = {(item["sheet"], item["cell"]) for item in by_code(report, "hardcoded_value_in_formula_range")}
    assert ("Model", "C2") in inconsistent
    assert ("Model", "C3") in hardcoded


def test_named_range_resolves_and_trace_returns_precedents():
    trace = trace_cell("model.xlsx", workbook_bytes(), "Model", "I1", depth=2)
    references = {node["reference"] for node in trace["precedents"]}
    assert "Model!A1:D1" in references
    assert "Assumptions!B2" in references
    assert trace["is_formula"] is True
    assert trace["calculation_state"] == "not_calculated"


def test_trace_returns_dependents_for_input_cell():
    trace = trace_cell("model.xlsx", workbook_bytes(), "Model", "A1")
    assert trace["is_formula"] is False
    assert "Model!B1" in {item["reference"] for item in trace["dependents"]}


def test_invalid_file_sheet_and_cell_are_rejected():
    with pytest.raises(FormulaAuditError):
        audit_workbook("bad.xlsx", b"not a zip")
    with pytest.raises(FormulaAuditError):
        audit_workbook("data.csv", b"a,b\n1,2")
    with pytest.raises(FormulaAuditError):
        trace_cell("model.xlsx", workbook_bytes(), "Missing", "A1")
    with pytest.raises(FormulaAuditError, match="supported range"):
        trace_cell("model.xlsx", workbook_bytes(), "Model", "XFE1")
    with pytest.raises(FormulaAuditError, match="supported range"):
        trace_cell("model.xlsx", workbook_bytes(), "Model", "A0")


def test_cycle_scan_obeys_edge_budget(monkeypatch):
    import backend.datasense_api.formula_audit as engine

    model = FormulaModel()
    a = FormulaCell("S", 1, 1, "=B1", refs=[Ref("range", "S", (2, 1, 2, 1))])
    b = FormulaCell("S", 1, 2, "=A1", refs=[Ref("range", "S", (1, 1, 1, 1))])
    model.formulas[a.key] = a
    model.formulas[b.key] = b
    model.by_sheet["S"].extend([a, b])
    monkeypatch.setattr(engine, "MAX_GRAPH_EDGES", 0)
    assert model.cycles() == []
    assert model.cycle_scan_complete is False


def test_archive_rejects_extreme_compression_ratio():
    archive_bytes = BytesIO()
    with ZipFile(archive_bytes, "w", ZIP_DEFLATED) as archive:
        archive.writestr("large.xml", "A" * 2_000_000)
    with pytest.raises(FormulaAuditError, match="compression ratio"):
        _validate_archive(archive_bytes.getvalue())


def test_formula_reference_to_3d_range_is_not_called_broken():
    wb = Workbook()
    wb.active.title = "Sheet1"
    wb.create_sheet("Sheet2")
    wb["Sheet1"]["A1"] = "=SUM(Sheet1:Sheet2!A1)"
    out = BytesIO()
    wb.save(out)
    wb.close()
    report = audit_workbook("three-d.xlsx", out.getvalue())
    assert not by_code(report, "broken_reference")
    assert by_code(report, "unsupported_reference")


def test_large_range_precedents_use_index_not_full_sheet_scan():
    import time
    from backend.datasense_api.formula_audit import FormulaCell, FormulaModel, Ref
    model = FormulaModel(sheets=["S"])
    # 8,000 formulas in column B, each referencing a huge range in column C
    # that contains only two formulas. The old implementation scanned all
    # 8,002 sheet formulas per query (quadratic); the index must not.
    targets = [FormulaCell("S", 5, 3, "=1+1"), FormulaCell("S", 99999, 3, "=2+2")]
    for cell in targets:
        model.formulas[cell.key] = cell
        model.by_sheet["S"].append(cell)
    for row in range(1, 8001):
        cell = FormulaCell("S", row, 2, "=SUM($C$1:$C$100000)",
                           refs=[Ref("range", "S", (3, 1, 3, 100000), "$C$1:$C$100000")])
        model.formulas[cell.key] = cell
        model.by_sheet["S"].append(cell)
    start = time.perf_counter()
    assert model.cycles() == []
    elapsed = time.perf_counter() - start
    assert elapsed < 2.0, f"cycle scan took {elapsed:.2f}s for 8k large-range formulas"
    sample = model.formulas[("S", 1, 2)]
    assert {c.key for c in model.precedents(sample)} == {c.key for c in targets}


def test_precedents_limit_bounds_neighbour_computation():
    from backend.datasense_api.formula_audit import FormulaCell, FormulaModel, Ref
    model = FormulaModel(sheets=["S"])
    for row in range(1, 501):
        cell = FormulaCell("S", row, 1, "=1+1")
        model.formulas[cell.key] = cell
        model.by_sheet["S"].append(cell)
    probe = FormulaCell("S", 1, 2, "=SUM($A$1:$A$500)",
                        refs=[Ref("range", "S", (1, 1, 1, 500), "$A$1:$A$500")])
    assert len(model.precedents(probe)) == 500
    assert len(model.precedents(probe, limit=10)) == 11  # stops just past the cap
