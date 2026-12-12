"""Safe, collision-resistant column name cleaning."""

import re
import pandas as pd
import streamlit as st


def propose_clean_names(columns) -> list[str]:
    proposals, used = [], set()
    for index, original in enumerate(columns):
        name = re.sub(r"[^0-9a-zA-Z]+", "_", str(original).strip().lower()).strip("_") or f"column_{index + 1}"
        candidate, suffix = name, 2
        while candidate.casefold() in used:
            candidate = f"{name}_{suffix}"
            suffix += 1
        used.add(candidate.casefold())
        proposals.append(candidate)
    return proposals


def rename_columns_by_position(data: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    if len(names) != data.shape[1] or any(not str(name).strip() for name in names):
        raise ValueError("Provide one non-empty name for every column.")
    cleaned = [str(name).strip() for name in names]
    if len({name.casefold() for name in cleaned}) != len(cleaned):
        raise ValueError("Column names must be unique (ignoring capitalization).")
    result = data.copy(deep=True)
    result.columns = cleaned
    return result


def render_column_cleaner(data: pd.DataFrame) -> None:
    st.header("Column Cleaning")
    proposed = propose_clean_names(data.columns)
    edits = st.data_editor(pd.DataFrame({"Original name": list(data.columns), "Proposed name": proposed}),
                           use_container_width=True, hide_index=True, disabled=["Original name"], key="column_name_editor")
    if st.button("Apply column names", key="apply_columns"):
        try:
            cleaned = rename_columns_by_position(data, edits["Proposed name"].tolist())
            st.session_state.pending_cleaned = cleaned
            changed = sum(str(a) != str(b) for a, b in zip(data.columns, cleaned.columns))
            st.session_state.pending_log = {"operation": "Column cleaning", "method": "User-confirmed names",
                                            "columns": list(data.columns), "modified": changed}
        except ValueError as exc:
            st.error(str(exc))
