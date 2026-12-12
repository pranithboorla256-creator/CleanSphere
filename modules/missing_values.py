"""Missing value inspection and explicit imputation operations."""

import pandas as pd
import streamlit as st


def missing_summary(data: pd.DataFrame) -> pd.DataFrame:
    counts = data.isna().sum()
    pct = counts / len(data) * 100 if len(data) else counts.astype(float)
    return pd.DataFrame({"Column": data.columns, "Missing": counts.to_numpy(), "Missing (%)": pct.to_numpy()})


def handle_missing_values(data: pd.DataFrame, columns: list[str], method: str,
                          custom_values: dict[str, object] | None = None) -> tuple[pd.DataFrame, int]:
    """Return a cleaned copy and number of missing cells handled."""
    result = data.copy(deep=True)
    chosen = [column for column in columns if column in result.columns]
    if method == "Remove rows":
        missing_cells = int(result[chosen].isna().sum().sum()) if chosen else 0
        result = result.dropna(subset=chosen) if chosen else result
        return result, missing_cells
    custom_values = custom_values or {}
    handled = 0
    for column in chosen:
        missing_count = int(result[column].isna().sum())
        if not missing_count:
            continue
        series = result[column]
        if method == "Mean" and pd.api.types.is_numeric_dtype(series):
            fill_value = series.mean()
        elif method == "Median" and pd.api.types.is_numeric_dtype(series):
            fill_value = series.median()
        elif method == "Mode":
            modes = series.mode(dropna=True)
            if modes.empty:
                continue
            fill_value = modes.iloc[0]
        elif method == "Custom Value":
            fill_value = custom_values.get(column)
            if fill_value is None:
                continue
            if pd.api.types.is_numeric_dtype(series):
                try:
                    parsed = pd.to_numeric(pd.Series([fill_value]), errors="raise").iloc[0]
                    if pd.api.types.is_integer_dtype(series) and float(parsed).is_integer():
                        parsed = int(parsed)
                    fill_value = parsed
                except (TypeError, ValueError, OverflowError) as exc:
                    raise ValueError(f"Custom value for numeric column '{column}' must be numeric.") from exc
        else:
            raise ValueError(f"Method '{method}' is not valid for column '{column}'.")
        if pd.isna(fill_value):
            continue
        result[column] = series.fillna(fill_value)
        handled += missing_count
    return result, handled


def render_missing_values(data: pd.DataFrame) -> None:
    st.header("Missing Value Handling")
    summary = missing_summary(data)
    available = summary.loc[summary["Missing"] > 0, "Column"].tolist()
    st.dataframe(summary.style.format({"Missing (%)": "{:.2f}%"}), use_container_width=True, hide_index=True)
    if not available:
        st.success("No missing values found.")
        return
    method = st.selectbox("Cleaning method", ["Remove rows", "Mean", "Median", "Mode", "Custom Value"])
    if method in {"Mean", "Median"}:
        eligible = [column for column in available if pd.api.types.is_numeric_dtype(data[column])]
        st.caption("Only numerical columns are available for mean or median imputation.")
    elif method == "Mode":
        eligible = [column for column in available if not pd.api.types.is_numeric_dtype(data[column])]
        st.caption("Only categorical/text columns are available for mode imputation.")
    else:
        eligible = available
    selected = st.multiselect("Columns to handle", eligible, default=eligible)
    customs: dict[str, object] = {}
    if method == "Custom Value":
        for column in selected:
            customs[column] = st.text_input(f"Custom value for {column}", key=f"missing_custom_{column}")
    if st.button("Apply missing value handling", key="apply_missing") and selected:
        try:
            cleaned, count = handle_missing_values(data, selected, method, customs)
            st.session_state.pending_cleaned = cleaned
            st.session_state.pending_log = {"operation": "Missing values", "method": method,
                                            "columns": selected, "handled": count}
        except (TypeError, ValueError) as exc:
            st.error(str(exc))
    st.caption("Imputation methods are applied per selected column. Mean and median are for numeric columns; mode works with any type.")
