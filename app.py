"""CleanSphere multi-phase Streamlit application."""

from hashlib import sha256
from pathlib import Path

import pandas as pd
import streamlit as st

from modules.column_cleaner import render_column_cleaner
from modules.data_overview import display_data_overview
from modules.data_validator import render_validator, validate_dataset
from modules.date_standardizer import render_date_standardizer
from modules.datatype_converter import render_datatype_converter
from modules.duplicate_handler import render_duplicate_handler
from modules.file_handler import FileHandlerError, read_dataset
from modules.missing_values import render_missing_values
from modules.report_generator import build_report_text, csv_bytes, excel_bytes, log_csv_bytes, pdf_bytes
from modules.text_standardizer import render_text_standardizer
from modules.workflow_state import commit_operation, undo_operation

st.set_page_config(page_title="CleanSphere", page_icon="🧹", layout="wide")
st.title("CleanSphere")
st.write("A modular workspace to inspect, clean, validate, and export tabular data.")

for key, default in {
    "original_data": None, "working_data": None, "dataset_fingerprint": None,
    "dataset_filename": "dataset.csv", "cleaning_log": [], "undo_stack": [],
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

pages = ["Home", "Dataset Upload", "Data Overview", "Missing Value Handling", "Duplicate Handling",
         "Text Standardization", "Date Standardization", "Column Cleaning", "Data Type Conversion",
         "Data Validation", "Cleaning Reports", "Download Center"]
page = st.sidebar.radio("Navigation", pages)

if page == "Dataset Upload":
    st.subheader("Dataset Upload")
    uploaded_file = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xls", "xlsx"],
                                     help="The source file is never overwritten.")
    if uploaded_file is not None:
        try:
            raw_bytes = uploaded_file.getvalue()
            fingerprint = sha256(raw_bytes).hexdigest()
            if fingerprint != st.session_state.dataset_fingerprint:
                data = read_dataset(uploaded_file, uploaded_file.name)
                st.session_state.original_data = data.copy(deep=True)
                st.session_state.working_data = data.copy(deep=True)
                st.session_state.dataset_filename = uploaded_file.name
                st.session_state.dataset_fingerprint = fingerprint
                st.session_state.cleaning_log = []
                st.session_state.undo_stack = []
                st.success(f"Loaded {uploaded_file.name}: {len(data):,} rows × {len(data.columns):,} columns.")
            else:
                st.success(f"{uploaded_file.name} is already loaded.")
        except FileHandlerError as exc:
            st.error(str(exc))

original = st.session_state.original_data
working = st.session_state.working_data
if page == "Home":
    st.subheader("Welcome")
    st.write("Upload a CSV or Excel dataset to begin. Your original upload is kept separately from a working copy.")
    st.markdown("**Workflow:** upload → inspect → clean selected issues → validate → export.")
    st.info("Cleaning actions only run when you choose an Apply button. The latest operation can be undone.")

if working is not None:
    st.sidebar.caption(f"Current dataset: {st.session_state.dataset_filename}")
    st.sidebar.caption(f"Working copy: {working.shape[0]:,} rows × {working.shape[1]:,} columns")
    if st.sidebar.button("Undo latest cleaning operation", disabled=not st.session_state.undo_stack):
        restored, stack, updated_log = undo_operation(st.session_state.undo_stack, st.session_state.cleaning_log)
        st.session_state.working_data = restored
        st.session_state.undo_stack = stack
        st.session_state.cleaning_log = updated_log
        st.rerun()

    working = st.session_state.working_data
    if page == "Data Overview":
        display_data_overview(working)
    elif page == "Missing Value Handling":
        render_missing_values(working)
    elif page == "Duplicate Handling":
        render_duplicate_handler(working)
    elif page == "Text Standardization":
        render_text_standardizer(working)
    elif page == "Date Standardization":
        render_date_standardizer(working)
    elif page == "Column Cleaning":
        render_column_cleaner(working)
    elif page == "Data Type Conversion":
        render_datatype_converter(working)
    elif page == "Data Validation":
        render_validator(working)
        st.download_button("Download validation details (CSV)", log_csv_bytes(
            [{"check": row["Check"], "status": row["Status"], "details": row["Details"]}
             for _, row in validate_dataset(working)[0].iterrows()]),
            file_name="cleansphere_validation.csv", mime="text/csv")
    elif page == "Cleaning Reports":
        st.subheader("Cleaning operation log")
        if st.session_state.cleaning_log:
            st.dataframe(pd.DataFrame(st.session_state.cleaning_log), use_container_width=True, hide_index=True)
        else:
            st.info("No cleaning operations have been applied yet.")
        _, validation = validate_dataset(working)
        report = build_report_text(st.session_state.dataset_filename, original, working,
                                   st.session_state.cleaning_log, validation)
        st.text_area("Report preview", report, height=320)
        st.caption(f"Validation: {validation['passed']} passed, {validation['failed']} failed, {validation['warnings']} warnings.")
    elif page == "Download Center":
        st.subheader("Download Center")
        _, validation = validate_dataset(working)
        report = build_report_text(st.session_state.dataset_filename, original, working,
                                   st.session_state.cleaning_log, validation)
        stem = Path(st.session_state.dataset_filename).stem or "dataset"
        c1, c2 = st.columns(2)
        c1.download_button("Download cleaned CSV", csv_bytes(working), f"{stem}_cleaned.csv", "text/csv")
        c2.download_button("Download cleaned Excel", excel_bytes(working), f"{stem}_cleaned.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        c3, c4 = st.columns(2)
        c3.download_button("Download cleaning report (TXT)", report.encode("utf-8"), "cleansphere_report.txt", "text/plain")
        c4.download_button("Download cleaning report (PDF)", pdf_bytes(report), "cleansphere_report.pdf", "application/pdf")
        st.download_button("Download cleaning log (CSV)", log_csv_bytes(st.session_state.cleaning_log),
                           "cleansphere_cleaning_log.csv", "text/csv")
        st.subheader("Current data preview")
        st.dataframe(working.head(20), use_container_width=True)

    # Cleaning modules propose a new copy. Commit it only after an explicit Apply action.
    pending = st.session_state.pop("pending_cleaned", None)
    pending_log = st.session_state.pop("pending_log", None)
    removed = st.session_state.pop("pending_removed", None)
    if pending is not None and pending_log is not None:
        before, cleaned, entry = commit_operation(st.session_state.working_data, pending, pending_log)
        st.session_state.undo_stack.append(before)
        st.session_state.working_data = cleaned
        st.session_state.cleaning_log.append(entry)
        st.success(f"{entry['operation']} applied. {entry['details']}")
        st.subheader("Before-and-after comparison")
        left, right = st.columns(2)
        left.metric("Before", f"{before.shape[0]:,} rows × {before.shape[1]:,} columns")
        right.metric("After", f"{cleaned.shape[0]:,} rows × {cleaned.shape[1]:,} columns")
        if removed is not None:
            st.markdown("**Removed records**")
            st.dataframe(removed, use_container_width=True)
        st.markdown("**Updated preview**")
        st.dataframe(cleaned.head(10), use_container_width=True)
        st.info("The original uploaded dataset remains unchanged. Use the sidebar to undo this operation.")
else:
    if page not in {"Home", "Dataset Upload"}:
        st.info("Upload a dataset first using the Dataset Upload page.")
