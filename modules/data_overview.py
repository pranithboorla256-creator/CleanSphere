"""Reusable dataset overview calculations and Streamlit dashboard."""

import pandas as pd
import streamlit as st


def get_dataset_dimensions(data: pd.DataFrame) -> dict[str, int]:
    """Return row and column counts without modifying the input frame."""
    return {"rows": int(data.shape[0]), "columns": int(data.shape[1])}


def get_missing_values_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Return missing-value counts and percentages for each column."""
    counts = data.isna().sum()
    percentages = counts.div(len(data)).mul(100) if len(data) else counts.astype(float)
    return pd.DataFrame(
        {
            "Column": data.columns,
            "Missing values": counts.to_numpy(dtype=int),
            "Missing (%)": percentages.to_numpy(dtype=float),
        }
    )


def get_column_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Return each column's name, dtype, and count of distinct non-null values."""
    return pd.DataFrame(
        {
            "Column": list(data.columns),
            "Data type": [str(dtype) for dtype in data.dtypes],
            "Unique values": [int(data[column].nunique(dropna=True)) for column in data.columns],
        }
    )


def get_numerical_statistics(data: pd.DataFrame) -> pd.DataFrame:
    """Return common descriptive statistics for numeric columns."""
    numeric_data = data.select_dtypes(include="number")
    if numeric_data.shape[1] == 0:
        return pd.DataFrame(columns=["Column", "Mean", "Median", "Minimum", "Maximum", "Std. deviation"])

    stats = numeric_data.agg(["mean", "median", "min", "max", "std"]).T
    stats = stats.rename(
        columns={"mean": "Mean", "median": "Median", "min": "Minimum", "max": "Maximum", "std": "Std. deviation"}
    )
    stats.index.name = "Column"
    return stats.reset_index()


def get_total_duplicates(data: pd.DataFrame) -> int:
    """Count repeated rows, excluding each duplicate group's first occurrence."""
    return int(data.duplicated().sum())


def display_data_overview(data: pd.DataFrame) -> None:
    """Render the data quality dashboard for a dataset without changing it."""
    st.header("Data Overview")
    st.write("Inspect dataset structure and quality before choosing any cleaning steps.")

    dimensions = get_dataset_dimensions(data)
    missing_summary = get_missing_values_summary(data)
    total_missing = int(missing_summary["Missing values"].sum())
    duplicate_count = get_total_duplicates(data)

    row_card, column_card, missing_card, duplicate_card = st.columns(4)
    row_card.metric("Total rows", f"{dimensions['rows']:,}")
    column_card.metric("Total columns", f"{dimensions['columns']:,}")
    missing_card.metric("Missing values", f"{total_missing:,}")
    duplicate_card.metric("Duplicate records", f"{duplicate_count:,}")

    st.subheader("Missing values analysis")
    if missing_summary.empty:
        st.info("No columns are available to analyze.")
    else:
        st.dataframe(
            missing_summary.style.format({"Missing (%)": "{:.2f}%"}),
            use_container_width=True,
            hide_index=True,
        )
        st.caption("Missing value percentages use the number of dataset rows as the denominator.")
        st.markdown("**Missing values by column**")
        chart_data = missing_summary.set_index("Column")[["Missing values"]]
        st.bar_chart(chart_data, use_container_width=True)

    st.subheader("Column details")
    column_summary = get_column_summary(data)
    if column_summary.empty:
        st.info("No columns are available to analyze.")
    else:
        st.dataframe(column_summary, use_container_width=True, hide_index=True)

    st.subheader("Numerical statistics")
    numerical_statistics = get_numerical_statistics(data)
    if numerical_statistics.empty:
        st.info("No numerical columns are available for statistical summaries.")
    else:
        st.dataframe(
            numerical_statistics.style.format(
                {column: "{:.2f}" for column in numerical_statistics.columns if column != "Column"},
                na_rep="—",
            ),
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Dataset preview")
    if data.empty:
        st.info("The dataset has no rows to preview.")
    else:
        st.dataframe(data.head(10), use_container_width=True, hide_index=True)
