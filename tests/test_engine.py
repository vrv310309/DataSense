import numpy as np
import pandas as pd
import pytest

from datasense.engine import (
    add_derived_column,
    clean_frame,
    column_profile,
    normalize_columns,
    outlier_report,
    quality_summary,
    top_correlations,
)


def sample_frame():
    return pd.DataFrame({
        "sales": [10.0, 20.0, 30.0, 40.0, 1000.0, np.nan],
        "cost": [5.0, 10.0, 15.0, 20.0, 500.0, 3.0],
        "region": ["N", "S", "N", "W", "S", None],
    })


def test_normalize_duplicate_and_blank_column_names():
    frame = pd.DataFrame([[1, 2, 3]], columns=[" A ", "A", ""])
    result = normalize_columns(frame)
    assert result.columns.tolist() == ["A", "A_2", "column_3"]


def test_quality_summary_counts_missing_and_duplicates():
    frame = pd.DataFrame({"a": [1, 1, None], "b": ["x", "x", "y"]})
    result = quality_summary(frame)
    assert result["missing_cells"] == 1
    assert result["duplicate_rows"] == 1
    assert result["rows"] == 3


def test_profile_reports_non_null_and_unique():
    result = column_profile(pd.DataFrame({"a": [1, None, 1]}))
    assert result.loc[0, "Non-null"] == 2
    assert result.loc[0, "Unique"] == 1
    assert result.loc[0, "Missing (%)"] == pytest.approx(33.33, abs=.01)


def test_clean_median_and_duplicate_removal():
    frame = pd.DataFrame({"n": [1.0, None, 3.0, 3.0], "label": ["a", "b", "c", "c"]})
    result, changes = clean_frame(frame, "Fill numeric with median", drop_duplicates=True)
    assert result["n"].isna().sum() == 0
    assert len(result) == 3
    assert changes["rows_removed"] == 1


def test_clean_drop_rows():
    frame = pd.DataFrame({"a": [1, None, 3]})
    result, changes = clean_frame(frame, "Drop rows with missing values")
    assert len(result) == 2
    assert changes["rows_removed"] == 1


def test_derived_division_handles_zero_as_missing():
    frame = pd.DataFrame({"revenue": [10.0, 20.0], "units": [2.0, 0.0]})
    result = add_derived_column(frame, "price_per_unit", "Divide", "revenue", "units")
    assert result.loc[0, "price_per_unit"] == 5
    assert pd.isna(result.loc[1, "price_per_unit"])


def test_derived_log1p_and_existing_name_validation():
    frame = pd.DataFrame({"value": [0.0, 1.0, -1.0]})
    result = add_derived_column(frame, "log_value", "Log1p", "value")
    assert result.loc[0, "log_value"] == 0
    assert pd.isna(result.loc[2, "log_value"])
    with pytest.raises(ValueError):
        add_derived_column(frame, "value", "Log1p", "value")


def test_outlier_report_flags_extreme_value():
    result = outlier_report(sample_frame(), "IQR")
    sales = result[result["Column"] == "sales"].iloc[0]
    assert sales["Flagged"] >= 1


def test_top_correlations_returns_sorted_relationships():
    frame = pd.DataFrame({"a": [1, 2, 3, 4], "b": [2, 4, 6, 8], "c": [4, 3, 2, 1]})
    result = top_correlations(frame)
    assert len(result) == 3
    assert abs(result.iloc[0]["Correlation"]) == pytest.approx(1.0)


def test_export_sanitizer_neutralises_formula_injection():
    import io
    import pandas as pd
    from openpyxl import load_workbook
    from datasense.engine import escape_formula_cell, sanitize_frame_for_export
    frame = pd.DataFrame({"=cmd": ["=2+2", "+SUM(A1:A2)", "-2+3", "@SUM(1)", " =HYPERLINK(1)", "safe", -5]})
    safe = sanitize_frame_for_export(frame)
    assert list(safe.columns) == ["'=cmd"]
    assert safe.iloc[0, 0] == "'=2+2"
    assert safe.iloc[5, 0] == "safe"
    assert safe.iloc[6, 0] == -5  # numbers untouched
    assert escape_formula_cell("plain") == "plain"
    # CSV and Excel exports must not contain a live formula.
    assert "'=2+2" in safe.to_csv(index=False)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        safe.to_excel(writer, index=False)
    buffer.seek(0)
    sheet = load_workbook(buffer).active
    assert sheet["A2"].data_type != "f"
    assert sheet["A2"].value == "'=2+2"
