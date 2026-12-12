"""Read-only data quality validation checks."""

import numpy as np
import pandas as pd
import streamlit as st


def validate_dataset(data: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    checks = []
    def add(name, passed, severity="Fail", details=""):
        checks.append({"Check": name, "Status": "Passed" if passed else severity, "Details": details})
    add("No missing values", not data.isna().any().any(), "Warning", f"{int(data.isna().sum().sum())} missing cells")
    add("No complete duplicate rows", not data.duplicated().any(), "Warning", f"{int(data.duplicated().sum())} duplicate rows")
    add("Column names are unique", data.columns.is_unique and len(set(map(str.casefold, map(str, data.columns)))) == len(data.columns))
    add("No empty columns", not any(data[column].isna().all() for column in data.columns))
    add("No empty rows", not data.isna().all(axis=1).any(), "Warning", f"{int(data.isna().all(axis=1).sum())} fully empty rows")
    for column in data.select_dtypes(include="number").columns:
        values = data[column]
        add(f"Finite numbers: {column}", bool(np.isfinite(values.dropna()).all()), "Warning", "Infinite numeric values detected" if not np.isfinite(values.dropna()).all() else "")
        add(f"Basic range: {column}", bool((values.dropna() >= 0).all()), "Warning", "Negative values found; confirm whether these are valid")
    for column in data.select_dtypes(include=["object", "string"]).columns:
        values = data[column].dropna()
        if values.empty:
            continue
        value_types = {type(value).__name__ for value in values}
        if len(value_types) > 1:
            add(f"Consistent data type: {column}", False, "Warning",
                "Mixed values found: " + ", ".join(sorted(value_types)))
        numeric = pd.to_numeric(values, errors="coerce")
        parsed_count = int(numeric.notna().sum())
        if 0 < parsed_count < len(values):
            add(f"Invalid numeric values: {column}", False, "Warning",
                f"{len(values) - parsed_count} non-empty values are not numeric")
    for column in data.columns:
        if "date" in str(column).casefold() or pd.api.types.is_datetime64_any_dtype(data[column]):
            if not pd.api.types.is_datetime64_any_dtype(data[column]):
                nonempty = data[column].dropna().astype(str)
                parseable = pd.to_datetime(nonempty, errors="coerce", format="mixed").notna()
                add(f"Valid dates: {column}", bool(parseable.all()), "Warning", f"{int((~parseable).sum())} invalid date values")
    table = pd.DataFrame(checks)
    passed = int((table["Status"] == "Passed").sum())
    failed = int((table["Status"] == "Fail").sum())
    warnings = int((table["Status"] == "Warning").sum())
    summary = {"total": len(table), "passed": passed, "failed": failed, "warnings": warnings,
               "score": round(passed / len(table) * 100, 1) if len(table) else 100.0}
    return table, summary


def render_validator(data: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    st.header("Data Validation")
    table, summary = validate_dataset(data)
    a, b, c, d = st.columns(4)
    a.metric("Quality score", f"{summary['score']:.1f}%")
    b.metric("Passed", summary["passed"])
    c.metric("Failed", summary["failed"])
    d.metric("Warnings", summary["warnings"])
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.caption("Validation is read-only. Range checks flag negative numeric values for review; they do not assume every column must be non-negative.")
    return table, summary
