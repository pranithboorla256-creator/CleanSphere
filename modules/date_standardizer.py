"""Explicit-format date parsing that avoids guessing ambiguous values."""

import pandas as pd
import streamlit as st

DATE_FORMATS = {"DD/MM/YYYY": "%d/%m/%Y", "MM/DD/YYYY": "%m/%d/%Y", "YYYY-MM-DD": "%Y-%m-%d",
                "DD-MM-YYYY": "%d-%m-%Y", "DD-Mon-YYYY": "%d-%b-%Y"}


def possible_date_columns(data: pd.DataFrame) -> list[str]:
    candidates = []
    for column in data.columns:
        if pd.api.types.is_datetime64_any_dtype(data[column]) or any(token in str(column).casefold() for token in ("date", "time", "dob")):
            candidates.append(column)
    return candidates


def standardize_dates(data: pd.DataFrame, column: str, input_format: str, invalid_action: str = "Preserve invalid values") -> tuple[pd.DataFrame, int, int]:
    if input_format not in DATE_FORMATS or invalid_action not in {"Preserve invalid values", "Mark invalid as missing"}:
        raise ValueError("Choose a supported date format and invalid-value action.")
    if column not in data.columns:
        raise ValueError(f"Column '{column}' does not exist in the dataset.")
    result = data.copy(deep=True)
    original = result[column]
    parsed = pd.to_datetime(original, format=DATE_FORMATS[input_format], errors="coerce")
    invalid = original.notna() & parsed.isna()
    success_count = int((original.notna() & parsed.notna()).sum())
    failure_count = int(invalid.sum())
    if invalid_action == "Preserve invalid values" and failure_count:
        result[column] = parsed.astype("object")
        result.loc[invalid, column] = original.loc[invalid]
    else:
        result[column] = parsed
    return result, success_count, failure_count


def render_date_standardizer(data: pd.DataFrame) -> None:
    st.header("Date Standardization")
    columns = list(data.columns)
    if not columns:
        st.info("No columns are available.")
        return
    candidates = possible_date_columns(data)
    column = st.selectbox("Date column", columns, index=columns.index(candidates[0]) if candidates else 0)
    fmt_label = st.selectbox("Input format (explicit; ambiguous dates are never guessed)", list(DATE_FORMATS))
    output_format = st.selectbox("Output display format", ["DD-MM-YYYY", "DD/MM/YYYY", "YYYY-MM-DD"])
    invalid_action = st.radio("Invalid values", ["Preserve invalid values", "Mark invalid as missing"], horizontal=True)
    converted, successes, failures = standardize_dates(data, column, fmt_label, invalid_action)
    output_formats = {"DD-MM-YYYY": "%d-%m-%Y", "DD/MM/YYYY": "%d/%m/%Y", "YYYY-MM-DD": "%Y-%m-%d"}
    preview = pd.DataFrame({"Before": data[column].head(20), "After": converted[column].head(20).map(
        lambda x: x.strftime(output_formats[output_format]) if isinstance(x, pd.Timestamp) else x)})
    st.dataframe(preview, use_container_width=True)
    st.caption(f"Preview conversion: {successes} valid, {failures} invalid values. Values are stored as Pandas datetimes; the selected format controls the preview display.")
    if st.button("Apply date conversion", key="apply_dates"):
        st.session_state.pending_cleaned = converted
        st.session_state.pending_log = {"operation": "Date conversion", "method": fmt_label + f"; display {output_format}",
                                        "columns": [column], "converted": successes, "invalid": failures}
