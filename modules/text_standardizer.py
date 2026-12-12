"""Text normalization helpers and UI."""

import re
import pandas as pd
import streamlit as st


def text_columns(data: pd.DataFrame) -> list[str]:
    return [column for column in data.columns if pd.api.types.is_object_dtype(data[column]) or pd.api.types.is_string_dtype(data[column]) or isinstance(data[column].dtype, pd.CategoricalDtype)]


def standardize_text(data: pd.DataFrame, columns: list[str], case: str = "Preserve", replacements: dict[str, str] | None = None,
                     normalize_gender: bool = True) -> tuple[pd.DataFrame, int]:
    result = data.copy(deep=True)
    replacements = replacements or {}
    mapping = {str(k).strip().casefold(): str(v) for k, v in replacements.items()}
    genders = {"m": "Male", "male": "Male", "f": "Female", "female": "Female"}
    changed = 0
    for column in columns:
        if column not in result.columns or column not in text_columns(data):
            continue
        old = result[column]
        def clean(value):
            if pd.isna(value):
                return value
            normalized = re.sub(r"\s+", " ", str(value)).strip()
            if normalized.casefold() in mapping:
                normalized = mapping[normalized.casefold()]
            elif normalize_gender and normalized.casefold() in genders:
                normalized = genders[normalized.casefold()]
            elif case == "lowercase":
                normalized = normalized.lower()
            elif case == "UPPERCASE":
                normalized = normalized.upper()
            elif case == "Title Case":
                normalized = normalized.title()
            return normalized
        new = old.map(clean)
        changed += int((old.astype("string").fillna("<NA>") != new.astype("string").fillna("<NA>")).sum())
        result[column] = new
    return result, changed


def render_text_standardizer(data: pd.DataFrame) -> None:
    st.header("Text Standardization")
    columns = text_columns(data)
    if not columns:
        st.info("No text or categorical columns found.")
        return
    selected = st.multiselect("Text columns", columns, default=columns)
    case = st.selectbox("Capitalization", ["Preserve", "lowercase", "UPPERCASE", "Title Case"])
    gender = st.checkbox("Normalize common gender values (M/Male, F/Female)", True)
    st.caption("Custom replacements use original value → standardized value, one pair per line.")
    raw = st.text_area("Custom replacements", placeholder="nyc -> New York\nN.Y.C. -> New York")
    replacements = {}
    for line in raw.splitlines():
        if "->" in line:
            old, new = line.split("->", 1)
            replacements[old.strip()] = new.strip()
    if selected:
        standardized, _ = standardize_text(data, selected, case, replacements, gender)
        before_after = pd.concat([
            pd.DataFrame({"Column": column, "Before": pd.Series(data[column].dropna().astype(str).unique()),
                          "After": pd.Series(standardized[column].dropna().astype(str).unique())})
            for column in selected
        ], ignore_index=True).fillna("")
        st.dataframe(before_after, use_container_width=True)
    if st.button("Apply text standardization", key="apply_text") and selected:
        cleaned, count = standardize_text(data, selected, case, replacements, gender)
        st.session_state.pending_cleaned = cleaned
        st.session_state.pending_log = {"operation": "Text standardization", "method": case,
                                        "columns": selected, "modified": count}
