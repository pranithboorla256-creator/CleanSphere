"""Loss-aware data type conversions."""

import pandas as pd
import streamlit as st


def convert_series(series: pd.Series, target: str, date_format: str | None = None) -> tuple[pd.Series, int, int]:
    """Convert only when every non-null value is safely representable; otherwise return original."""
    non_null = series.notna()
    try:
        if target == "Integer":
            numeric = pd.to_numeric(series, errors="coerce")
            bad = non_null & (numeric.isna() | ((numeric % 1) != 0))
            converted = numeric.astype("Int64")
        elif target == "Float":
            converted = pd.to_numeric(series, errors="coerce")
            bad = non_null & converted.isna()
        elif target == "String":
            converted = series.astype("string")
            bad = pd.Series(False, index=series.index)
        elif target == "Boolean":
            mapping = {"true": True, "false": False, "1": True, "0": False, "yes": True, "no": False}
            converted = series.map(lambda value: mapping.get(str(value).strip().casefold()) if pd.notna(value) else pd.NA).astype("boolean")
            bad = non_null & converted.isna()
        elif target == "Datetime":
            if not date_format:
                raise ValueError("Specify an explicit datetime format to avoid ambiguous date parsing.")
            converted = pd.to_datetime(series, format=date_format, errors="coerce")
            bad = non_null & converted.isna()
        else:
            raise ValueError("Unsupported target type.")
        failures = int(bad.sum())
        if failures:
            return series.copy(), int(non_null.sum()) - failures, failures
        return converted, int(non_null.sum()), 0
    except (TypeError, ValueError, OverflowError):
        return series.copy(), 0, int(non_null.sum())


def render_datatype_converter(data: pd.DataFrame) -> None:
    st.header("Data Type Conversion")
    if not len(data.columns):
        st.info("No columns are available.")
        return
    column = st.selectbox("Column", list(data.columns), key="dtype_column")
    st.caption(f"Current type: {data[column].dtype}")
    target = st.selectbox("Target type", ["Integer", "Float", "String", "Boolean", "Datetime"])
    fmt = st.text_input("Datetime format (required for unambiguous parsing)", placeholder="%Y-%m-%d") if target == "Datetime" else None
    converted, successes, failures = convert_series(data[column], target, fmt or None)
    st.dataframe(pd.DataFrame({"Before": data[column].head(20), "After": converted.head(20)}), use_container_width=True)
    st.caption(f"{successes} values convertible; {failures} incompatible. Conversion is blocked if any non-missing value would be lost.")
    if st.button("Apply conversion", key="apply_dtype"):
        if failures:
            st.error("Conversion was not applied because incompatible values remain.")
        else:
            result = data.copy(deep=True)
            result[column] = converted
            st.session_state.pending_cleaned = result
            st.session_state.pending_log = {"operation": "Data type conversion", "method": target,
                                            "columns": [column], "converted": successes, "failed": failures}
