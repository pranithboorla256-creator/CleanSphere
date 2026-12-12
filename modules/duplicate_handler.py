"""Duplicate inspection and removal operations."""

import pandas as pd
import streamlit as st


def find_duplicates(data: pd.DataFrame, subset: list[str] | None = None, keep: str | bool = False) -> pd.DataFrame:
    return data.loc[data.duplicated(subset=subset or None, keep=keep)].copy()


def remove_duplicates(data: pd.DataFrame, subset: list[str] | None = None, keep: str = "first") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (cleaned copy, removed rows); keep='all' drops all duplicate groups."""
    if keep not in {"first", "last", "all"}:
        raise ValueError("keep must be 'first', 'last', or 'all'.")
    duplicate_mask = data.duplicated(subset=subset or None, keep=False if keep == "all" else keep)
    removed = data.loc[duplicate_mask].copy()
    result = data.loc[~duplicate_mask].copy() if keep == "all" else data.drop_duplicates(subset=subset or None, keep=keep).copy()
    return result, removed


def render_duplicate_handler(data: pd.DataFrame) -> None:
    st.header("Duplicate Handling")
    subset = st.multiselect("Compare these columns (empty means complete rows)", list(data.columns), key="dupe_columns")
    duplicates = find_duplicates(data, subset=subset or None, keep=False)
    st.metric("Duplicate records", len(duplicates))
    st.caption(f"{len(duplicates) / len(data) * 100:.2f}% of rows" if len(data) else "0% of rows")
    if duplicates.empty:
        st.info("No duplicate records found for this selection.")
        return
    st.dataframe(duplicates, use_container_width=True)
    choice = st.selectbox("Removal option", ["Keep first occurrence", "Keep last occurrence", "Remove all duplicate groups"])
    keep = {"Keep first occurrence": "first", "Keep last occurrence": "last", "Remove all duplicate groups": "all"}[choice]
    if st.button("Apply duplicate removal", key="apply_duplicates"):
        cleaned, removed = remove_duplicates(data, subset or None, keep)
        st.session_state.pending_cleaned = cleaned
        st.session_state.pending_log = {"operation": "Duplicate removal", "method": choice,
                                        "columns": subset or list(data.columns), "removed": len(removed)}
        st.session_state.pending_removed = removed
