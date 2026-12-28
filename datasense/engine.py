"""Pure, testable dataframe operations used by the DataSense UI."""
from __future__ import annotations

from itertools import combinations
from typing import Any

import re

import numpy as np
import pandas as pd


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    names: list[str] = []
    used: set[str] = set()
    for index, raw in enumerate(result.columns, start=1):
        name = str(raw).strip() or f"column_{index}"
        if name in used:
            # Suffix until unique: ["A", "A_2", "A"] must not yield two "A_2".
            suffix = 2
            while f"{name}_{suffix}" in used:
                suffix += 1
            name = f"{name}_{suffix}"
        used.add(name)
        names.append(name)
    result.columns = names
    return result


def column_profile(frame: pd.DataFrame) -> pd.DataFrame:
    missing = frame.isna().sum()
    rows = max(len(frame), 1)
    return pd.DataFrame({
        "Column": frame.columns.astype(str),
        "Data type": [str(dtype) for dtype in frame.dtypes],
        "Non-null": [int(frame[col].notna().sum()) for col in frame.columns],
        "Missing": [int(missing[col]) for col in frame.columns],
        "Missing (%)": [round(float(missing[col]) / rows * 100, 2) for col in frame.columns],
        "Unique": [int(frame[col].nunique(dropna=True)) for col in frame.columns],
    })


def quality_summary(frame: pd.DataFrame) -> dict[str, int | float]:
    cells = max(frame.shape[0] * frame.shape[1], 1)
    missing = int(frame.isna().to_numpy().sum())
    return {
        "rows": int(frame.shape[0]),
        "columns": int(frame.shape[1]),
        "missing_cells": missing,
        "missing_percent": round(missing / cells * 100, 2),
        "duplicate_rows": int(frame.duplicated().sum()),
        "constant_columns": int(sum(frame[col].nunique(dropna=False) <= 1 for col in frame.columns)),
    }


def outlier_report(frame: pd.DataFrame, method: str = "IQR", z_threshold: float = 3.0) -> pd.DataFrame:
    if method not in {"IQR", "Z-score"}:
        raise ValueError(f"Unknown outlier method: {method!r}. Use 'IQR' or 'Z-score'.")
    records: list[dict[str, Any]] = []
    for col in frame.select_dtypes(include=np.number).columns:
        values = pd.to_numeric(frame[col], errors="coerce").dropna()
        if len(values) < 4:
            continue
        if method == "IQR":
            q1, q3 = values.quantile([0.25, 0.75])
            spread = q3 - q1
            low, high = q1 - 1.5 * spread, q3 + 1.5 * spread
            mask = (values < low) | (values > high)
            records.append({
                "Column": col, "Method": "IQR", "Lower bound": float(low),
                "Upper bound": float(high), "Flagged": int(mask.sum()),
            })
        else:
            mean, std = float(values.mean()), float(values.std(ddof=0))
            if std == 0 or not np.isfinite(std):
                flagged = 0
            else:
                flagged = int((((values - mean) / std).abs() > z_threshold).sum())
            records.append({
                "Column": col, "Method": f"Z-score > {z_threshold:g}",
                "Lower bound": mean - z_threshold * std,
                "Upper bound": mean + z_threshold * std, "Flagged": flagged,
            })
    return pd.DataFrame(records, columns=["Column", "Method", "Lower bound", "Upper bound", "Flagged"])


def clean_frame(
    frame: pd.DataFrame,
    missing_strategy: str = "Keep as-is",
    fill_value: str = "",
    drop_duplicates: bool = False,
    drop_empty_columns: bool = False,
) -> tuple[pd.DataFrame, dict[str, int]]:
    result = frame.copy()
    before_rows, before_cols = result.shape
    if drop_duplicates:
        result = result.drop_duplicates()
    if drop_empty_columns:
        result = result.dropna(axis=1, how="all")
    if missing_strategy == "Drop rows with missing values":
        result = result.dropna()
    elif missing_strategy == "Fill numeric with median":
        for col in result.select_dtypes(include=np.number).columns:
            median = result[col].median()
            if pd.notna(median):
                result[col] = result[col].fillna(median)
    elif missing_strategy == "Fill numeric with mean":
        for col in result.select_dtypes(include=np.number).columns:
            mean = result[col].mean()
            if pd.notna(mean):
                result[col] = result[col].fillna(mean)
    elif missing_strategy == "Fill all missing with value":
        result = result.fillna(fill_value)
    elif missing_strategy != "Keep as-is":
        raise ValueError(f"Unknown missing-value strategy: {missing_strategy}")
    return result, {
        "rows_removed": int(before_rows - result.shape[0]),
        "columns_removed": int(before_cols - result.shape[1]),
        "cells_remaining_missing": int(result.isna().to_numpy().sum()),
    }


def add_derived_column(
    frame: pd.DataFrame, new_name: str, operation: str,
    left: str, right: str | None = None,
) -> pd.DataFrame:
    name = new_name.strip()
    if not name:
        raise ValueError("Enter a name for the new column.")
    if name in frame.columns:
        raise ValueError(f"A column named '{name}' already exists.")
    numeric = frame.select_dtypes(include=np.number).columns
    if left not in numeric:
        raise ValueError("Choose a numeric source column.")
    result = frame.copy()
    a = pd.to_numeric(result[left], errors="coerce")
    if operation == "Log1p":
        result[name] = np.log1p(a.where(a >= 0))
        return result
    if right not in numeric:
        raise ValueError("Choose a numeric second column.")
    b = pd.to_numeric(result[right], errors="coerce")
    if operation == "Add":
        values = a + b
    elif operation == "Subtract":
        values = a - b
    elif operation == "Multiply":
        values = a * b
    elif operation == "Divide":
        values = a.div(b.where(b != 0))
    elif operation == "Percent change (A vs B)":
        values = (a - b).div(b.where(b != 0)) * 100
    else:
        raise ValueError(f"Unknown feature operation: {operation}")
    result[name] = values.replace([np.inf, -np.inf], np.nan)
    return result


def top_correlations(frame: pd.DataFrame, limit: int = 8) -> pd.DataFrame:
    numeric = frame.select_dtypes(include=np.number)
    if numeric.shape[1] < 2:
        return pd.DataFrame(columns=["Feature A", "Feature B", "Correlation", "Strength"])
    corr = numeric.corr(min_periods=3)
    pairs = []
    for left, right in combinations(corr.columns, 2):
        value = corr.loc[left, right]
        if pd.notna(value):
            strength = "Strong" if abs(value) >= .7 else "Moderate" if abs(value) >= .4 else "Weak"
            pairs.append({"Feature A": left, "Feature B": right, "Correlation": float(value), "Strength": strength})
    pairs.sort(key=lambda row: abs(row["Correlation"]), reverse=True)
    return pd.DataFrame(pairs[:limit], columns=["Feature A", "Feature B", "Correlation", "Strength"])


def automatic_insights(frame: pd.DataFrame) -> list[str]:
    stats = quality_summary(frame)
    notes = [
        f"Dataset has {stats['rows']:,} rows and {stats['columns']:,} columns.",
        f"{stats['missing_cells']:,} missing cells ({stats['missing_percent']}% of all cells) and {stats['duplicate_rows']:,} duplicate rows.",
    ]
    numeric = frame.select_dtypes(include=np.number)
    if not numeric.empty:
        variable = numeric.nunique(dropna=True).sort_values(ascending=False)
        if not variable.empty:
            notes.append(f"'{variable.index[0]}' has the greatest numeric variety ({int(variable.iloc[0]):,} distinct values).")
        correlations = top_correlations(frame, limit=1)
        if not correlations.empty:
            pair = correlations.iloc[0]
            notes.append(f"Strongest pairwise relationship: {pair['Feature A']} vs {pair['Feature B']} (r = {pair['Correlation']:.2f}).")
    profile = column_profile(frame)
    if not profile.empty:
        worst = profile.sort_values("Missing (%)", ascending=False).iloc[0]
        if float(worst["Missing (%)"]) > 0:
            notes.append(f"'{worst['Column']}' has the most missing data ({worst['Missing (%)']}%).")
    return notes


_FORMULA_PREFIX = re.compile(r"^[\t\r ]*[=+\-@]")


def escape_formula_cell(value: Any) -> Any:
    """Neutralise spreadsheet formula injection in exported cells.

    A text cell starting with =, +, - or @ (optionally after tab/CR/space)
    would execute as a formula when the export is opened in a spreadsheet
    app. Prefixing with an apostrophe keeps it text. Mirrors the frontend
    CSV escaping so both products behave identically.
    """
    if isinstance(value, str) and _FORMULA_PREFIX.match(value):
        return "'" + value
    return value


def sanitize_frame_for_export(frame: pd.DataFrame) -> pd.DataFrame:
    """Copy of ``frame`` with formula-like text cells, column names and
    index labels escaped, safe for CSV/Excel export."""
    result = frame.copy()
    for col in result.columns:
        if result[col].dtype == object:
            result[col] = result[col].map(escape_formula_cell)
    result.columns = [escape_formula_cell(str(col)) for col in result.columns]
    if result.index.dtype == object:
        result.index = [escape_formula_cell(label) for label in result.index]
    return result
