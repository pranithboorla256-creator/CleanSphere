import pandas as pd
import pytest
from io import BytesIO
import runpy
import sys
from types import SimpleNamespace

from modules.column_cleaner import propose_clean_names, rename_columns_by_position, render_column_cleaner
from modules.data_validator import validate_dataset, render_validator
from modules.data_overview import (display_data_overview, get_column_summary, get_dataset_dimensions,
                                   get_missing_values_summary, get_numerical_statistics,
                                   get_total_duplicates)
from modules.date_standardizer import standardize_dates, render_date_standardizer
from modules.datatype_converter import convert_series, render_datatype_converter
from modules.duplicate_handler import find_duplicates, remove_duplicates, render_duplicate_handler
from modules.missing_values import handle_missing_values, missing_summary, render_missing_values
from modules.report_generator import build_report_text, csv_bytes, excel_bytes, pdf_bytes
from modules.text_standardizer import standardize_text, render_text_standardizer
from modules.file_handler import FileHandlerError, read_dataset
from modules.workflow_state import commit_operation, undo_operation


def test_csv_excel_upload_and_invalid_format():
    csv_source = BytesIO(b"id,name\n1,Ada\n2,Lin\n")
    csv_original = csv_source.getvalue()
    csv_data = read_dataset(csv_source, "people.csv")
    assert csv_data.shape == (2, 2)
    assert csv_source.getvalue() == csv_original
    excel_source = BytesIO(excel_bytes(csv_data))
    assert read_dataset(excel_source, "people.xlsx").equals(csv_data)
    with pytest.raises(FileHandlerError):
        read_dataset(BytesIO(b"not a table"), "people.json")


def test_data_overview_metrics_for_clean_and_corrupted_data():
    clean = pd.DataFrame({"score": [1, 2, 3], "group": ["a", "b", "c"]})
    assert get_dataset_dimensions(clean) == {"rows": 3, "columns": 2}
    assert get_missing_values_summary(clean)["Missing values"].tolist() == [0, 0]
    assert get_column_summary(clean)["Unique values"].tolist() == [3, 3]
    assert get_total_duplicates(clean) == 0
    assert get_numerical_statistics(clean).loc[0, "Mean"] == 2
    corrupted = pd.DataFrame({"score": [1.0, None, 1.0], "group": ["a", 2, "a"]})
    assert get_missing_values_summary(corrupted)["Missing values"].tolist() == [1, 0]
    assert get_total_duplicates(corrupted) == 1
    _, summary = validate_dataset(corrupted)
    assert summary["warnings"] > 0


def test_validator_reports_corrupted_quality_conditions():
    corrupted = pd.DataFrame({
        "numeric_text": ["1", "bad", None],
        "event_date": ["not-a-date", "2024-01-01", None],
        "empty_column": [None, None, None],
        "number": [-1.0, float("inf"), None],
        "mixed_type": [1, "two", None],
    })
    table, _ = validate_dataset(corrupted)
    check_names = set(table["Check"])
    assert "Invalid numeric values: numeric_text" in check_names
    assert "Valid dates: event_date" in check_names
    assert "Finite numbers: number" in check_names
    assert "Consistent data type: mixed_type" in check_names
    assert "No empty columns" in check_names and "No empty rows" in check_names


def test_commit_preserves_original_and_undo_restores_working_copy():
    original = pd.DataFrame({"value": [1.0, None]})
    working = original.copy(deep=True)
    cleaned, handled = handle_missing_values(working, ["value"], "Mean")
    prior, committed, log_entry = commit_operation(
        working, cleaned, {"operation": "Missing values", "method": "Mean", "columns": ["value"], "handled": handled})
    assert original.isna().sum().sum() == 1
    assert committed.isna().sum().sum() == 0
    restored, remaining, log = undo_operation([prior], [log_entry])
    assert restored.equals(working)
    assert not remaining and log[0]["undone"] is True and log[-1]["operation"] == "Undo"
    undo_report = build_report_text("original.csv", original, restored, log, {"score": 100})
    assert "Missing values handled: 0" in undo_report and "[UNDONE]" in undo_report


class FakeStreamlit:
    """Exercise module UI paths without starting a local Streamlit server."""
    def __init__(self):
        self.session_state = FakeSessionState()
        self.selected_page = "Home"
        self.undo_click = False
        self.uploaded_file = None
        self.downloads = []
        self.metrics = []
        self.tables = []
        self.input_values = {}
        self.select_values = {}
        self.page_number = 1
        self.sidebar = SimpleNamespace(radio=self._navigation, button=self._sidebar_button,
                                       caption=self._noop, markdown=self._noop)

    @staticmethod
    def _noop(*args, **kwargs):
        return None

    header = write = caption = success = subheader = info = markdown = metric = bar_chart = error = _noop

    def dataframe(self, data, *args, **kwargs):
        self.tables.append(data.copy() if isinstance(data, pd.DataFrame) else data)

    def columns(self, count, **kwargs):
        count = count if isinstance(count, int) else len(count)
        return [FakeColumn(self) for _ in range(count)]

    def _metric(self, label, value, *args, **kwargs):
        self.metrics.append((label, value))

    def selectbox(self, label, options, **kwargs):
        return self.select_values.get(label, list(options)[0])

    @staticmethod
    def multiselect(label, options, default=None, **kwargs):
        return list(default if default is not None else options)

    @staticmethod
    def radio(label, options, **kwargs):
        return list(options)[0]

    @staticmethod
    def checkbox(label, value=False, **kwargs):
        return value

    def text_input(self, label, *args, **kwargs):
        return self.input_values.get(label, "")

    @staticmethod
    def text_area(*args, **kwargs):
        return ""

    @staticmethod
    def button(*args, **kwargs):
        return True

    def _navigation(self, label, options, **kwargs):
        assert self.selected_page in options
        return self.selected_page

    def _sidebar_button(self, label, **kwargs):
        return self.undo_click and label.startswith("Undo")

    @staticmethod
    def set_page_config(*args, **kwargs):
        return None

    @staticmethod
    def title(*args, **kwargs):
        return None

    def file_uploader(self, *args, **kwargs):
        return self.uploaded_file

    def download_button(self, label, data, file_name=None, mime=None, **kwargs):
        self.downloads.append((label, data, file_name, mime))

    @staticmethod
    def rerun():
        return None

    @staticmethod
    def data_editor(data, **kwargs):
        return data

    @staticmethod
    def expander(*args, **kwargs):
        from contextlib import nullcontext
        return nullcontext()

    def number_input(self, label, min_value=1, **kwargs):
        return max(min_value, self.page_number)


class FakeColumn:
    def __init__(self, parent):
        self.parent = parent

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def metric(self, *args, **kwargs):
        return self.parent._metric(*args, **kwargs)

    def download_button(self, *args, **kwargs):
        self.parent.downloads.append(args)

    def text_input(self, label, *args, **kwargs):
        return self.parent.input_values.get(label, "")

    def selectbox(self, label, options, **kwargs):
        return self.parent.select_values.get(label, list(options)[0])

    def number_input(self, label, min_value=1, **kwargs):
        return max(min_value, self.parent.page_number)


def test_cleaning_and_inspection_ui_apply_paths(monkeypatch):
    from modules import column_cleaner, data_overview, data_validator, date_standardizer
    from modules import datatype_converter, duplicate_handler, missing_values, text_standardizer

    fake = FakeStreamlit()
    for module in (column_cleaner, data_overview, data_validator, date_standardizer,
                   datatype_converter, duplicate_handler, missing_values, text_standardizer):
        monkeypatch.setattr(module, "st", fake)

    display_data_overview(pd.DataFrame({"n": [1, 2], "text": ["a", "b"]}))
    _, validation = render_validator(pd.DataFrame({"n": [1, 2]}))
    assert validation["total"] > 0

    render_missing_values(pd.DataFrame({"n": [1.0, None]}))
    assert fake.session_state.pending_log["operation"] == "Missing values"
    assert len(fake.session_state.pending_cleaned) == 1

    render_duplicate_handler(pd.DataFrame({"id": [1, 1], "name": ["a", "a"]}))
    assert fake.session_state.pending_log["operation"] == "Duplicate removal"
    assert len(fake.session_state.pending_removed) == 1

    render_text_standardizer(pd.DataFrame({"gender": [" M ", "female"]}))
    assert fake.session_state.pending_cleaned["gender"].tolist() == ["Male", "Female"]

    render_date_standardizer(pd.DataFrame({"date": ["31/12/2024", "invalid"]}))
    assert fake.session_state.pending_log["operation"] == "Date conversion"
    assert fake.session_state.pending_log["invalid"] == 1

    render_column_cleaner(pd.DataFrame([[1]], columns=["Customer ID"]))
    assert fake.session_state.pending_cleaned.columns.tolist() == ["customer_id"]

    render_datatype_converter(pd.DataFrame({"count": ["1", "2"]}))
    assert str(fake.session_state.pending_cleaned["count"].dtype) == "Int64"


class FakeSessionState(dict):
    __getattr__ = dict.__getitem__

    def __setattr__(self, key, value):
        self[key] = value


def test_application_navigation_and_download_controls(monkeypatch):
    from modules import column_cleaner, data_overview, data_validator, date_standardizer
    from modules import datatype_converter, duplicate_handler, missing_values, text_standardizer
    fake = FakeStreamlit()
    monkeypatch.setitem(sys.modules, "streamlit", fake)
    for module in (column_cleaner, data_overview, data_validator, date_standardizer,
                   datatype_converter, duplicate_handler, missing_values, text_standardizer):
        monkeypatch.setattr(module, "st", fake)

    fixtures = {
        "Data Overview": pd.DataFrame({"score": [1, 2]}),
        "Missing Value Handling": pd.DataFrame({"score": [1.0, None]}),
        "Duplicate Handling": pd.DataFrame({"id": [1, 1], "name": ["a", "a"]}),
        "Text Standardization": pd.DataFrame({"gender": [" M ", "female"]}),
        "Date Standardization": pd.DataFrame({"date": ["31/12/2024"]}),
        "Column Cleaning": pd.DataFrame({"Customer ID": [1]}),
        "Data Type Conversion": pd.DataFrame({"id": ["1", "2"]}),
        "Data Validation": pd.DataFrame({"score": [1, 2]}),
        "Cleaning Reports": pd.DataFrame({"score": [1, 2]}),
        "Download Center": pd.DataFrame({"score": [1, 2]}),
    }
    for page in ["Home", "Dataset Upload", *fixtures]:
        fake.selected_page = page
        fake.downloads.clear()
        fake.metrics.clear()
        data = fixtures.get(page)
        fake.session_state = FakeSessionState({
            "original_data": data.copy(deep=True) if data is not None else None,
            "working_data": data.copy(deep=True) if data is not None else None,
            "dataset_fingerprint": "test", "dataset_filename": "test.csv",
            "cleaning_log": [], "undo_stack": [],
        })
        runpy.run_path("app.py")
        if page in {"Missing Value Handling", "Duplicate Handling", "Text Standardization",
                    "Date Standardization", "Column Cleaning", "Data Type Conversion"}:
            assert fake.session_state.cleaning_log
            assert fake.session_state.working_data is not fake.session_state.original_data
            pd.testing.assert_frame_equal(fake.session_state.original_data, data)
            assert {"Before", "After"}.issubset({label for label, _ in fake.metrics})
        if page == "Download Center":
            assert [item[0] for item in fake.downloads] == [
                "Download cleaned CSV", "Download cleaned Excel", "Download cleaning report (TXT)",
                "Download cleaning report (PDF)", "Download cleaning log (CSV)",
            ]
            assert fake.downloads[0][1].startswith(b"\xef\xbb\xbf")
            assert fake.downloads[1][1].startswith(b"PK")
            assert fake.downloads[2][1].startswith(b"CleanSphere")
            assert fake.downloads[3][1].startswith(b"%PDF-1.4")

    # Exercise the actual upload route with both supported file families.
    fake.session_state = FakeSessionState()
    fake.selected_page = "Dataset Upload"
    fake.uploaded_file = BytesIO(b"id,name\n1,Ada\n")
    fake.uploaded_file.name = "sample.csv"
    runpy.run_path("app.py")
    assert fake.session_state.original_data.to_dict("records") == [{"id": 1, "name": "Ada"}]
    excel_file = BytesIO(excel_bytes(pd.DataFrame({"id": [2], "name": ["Lin"]})))
    excel_file.name = "sample.xlsx"
    fake.uploaded_file = excel_file
    runpy.run_path("app.py")
    assert fake.session_state.dataset_filename == "sample.xlsx"
    assert fake.session_state.original_data.to_dict("records") == [{"id": 2, "name": "Lin"}]

    # Confirm the application route can restore the prior copy and preserve an undo audit entry.
    fake.selected_page = "Duplicate Handling"
    data = fixtures["Duplicate Handling"]
    fake.session_state = FakeSessionState({
        "original_data": data.copy(deep=True), "working_data": data.copy(deep=True),
        "dataset_fingerprint": "test", "dataset_filename": "test.csv", "cleaning_log": [], "undo_stack": [],
    })
    runpy.run_path("app.py")
    fake.selected_page = "Data Overview"
    fake.undo_click = True
    runpy.run_path("app.py")
    assert fake.session_state.working_data.equals(data)
    assert fake.session_state.cleaning_log[0]["undone"] is True
    assert fake.session_state.cleaning_log[-1]["operation"] == "Undo"


def test_missing_summary_and_imputation_preserve_input():
    data = pd.DataFrame({"n": [1.0, None, 3.0], "kind": ["x", None, "x"]})
    assert missing_summary(data)["Missing"].tolist() == [1, 1]
    assert missing_summary(data)["Missing (%)"].tolist() == pytest.approx([100 / 3, 100 / 3])
    mean_filled, count = handle_missing_values(data, ["n"], "Mean")
    assert count == 1 and mean_filled["n"].iloc[1] == 2
    median_filled, count = handle_missing_values(pd.DataFrame({"n": [1.0, 100.0, None]}), ["n"], "Median")
    assert count == 1 and median_filled["n"].iloc[2] == 50.5
    mode_filled, _ = handle_missing_values(data, ["kind"], "Mode")
    assert mode_filled["kind"].iloc[1] == "x"
    custom, _ = handle_missing_values(data, ["n"], "Custom Value", {"n": "9"})
    assert custom["n"].iloc[1] == 9
    dropped, rows = handle_missing_values(data, ["n"], "Remove rows")
    assert rows == 1 and len(dropped) == 2
    assert pd.isna(data.loc[1, "n"])


def test_duplicate_handling_modes_and_subset():
    data = pd.DataFrame({"id": [1, 1, 1, 2], "v": ["a", "a", "b", "c"]})
    assert len(find_duplicates(data)) == 2
    first, removed_first = remove_duplicates(data, ["id"], "first")
    last, removed_last = remove_duplicates(data, ["id"], "last")
    all_rows, removed_all = remove_duplicates(data, ["id"], "all")
    assert first["v"].tolist() == ["a", "c"]
    assert last["v"].tolist() == ["b", "c"]
    assert len(removed_first) == len(removed_last) == 2
    assert all_rows["id"].tolist() == [2] and len(removed_all) == 3


def test_text_standardization_and_numeric_safety():
    data = pd.DataFrame({"gender": [" m ", "FEMALE", "female"], "n": [1, 2, 3]})
    result, changed = standardize_text(data, ["gender", "n"], "Title Case", {" f ": "Female"})
    assert result["gender"].tolist() == ["Male", "Female", "Female"]
    assert result["n"].tolist() == [1, 2, 3]
    assert changed == 3
    mapped, _ = standardize_text(pd.DataFrame({"city": ["  new   york ", "NYC"]}), ["city"],
                                 "Preserve", {"nyc": "New York"}, normalize_gender=False)
    assert mapped["city"].tolist() == ["new york", "New York"]
    lower, _ = standardize_text(pd.DataFrame({"text": ["Two Words"]}), ["text"], "lowercase")
    upper, _ = standardize_text(pd.DataFrame({"text": ["Two Words"]}), ["text"], "UPPERCASE")
    assert lower.loc[0, "text"] == "two words" and upper.loc[0, "text"] == "TWO WORDS"


def test_date_formats_and_invalid_values():
    data = pd.DataFrame({"date": ["31/12/2024", "not-date", None]})
    preserved, success, failed = standardize_dates(data, "date", "DD/MM/YYYY")
    assert success == 1 and failed == 1 and preserved.loc[0, "date"].year == 2024
    assert preserved.loc[1, "date"] == "not-date"
    missing, _, _ = standardize_dates(data, "date", "DD/MM/YYYY", "Mark invalid as missing")
    assert pd.isna(missing.loc[1, "date"])


@pytest.mark.parametrize("label,raw", [
    ("DD/MM/YYYY", "31/12/2024"), ("MM/DD/YYYY", "12/31/2024"),
    ("YYYY-MM-DD", "2024-12-31"), ("DD-MM-YYYY", "31-12-2024"),
    ("DD-Mon-YYYY", "31-Dec-2024"),
])
def test_every_supported_date_format(label, raw):
    converted, success, failure = standardize_dates(pd.DataFrame({"date": [raw]}), "date", label)
    assert success == 1 and failure == 0
    assert converted.loc[0, "date"].strftime("%Y-%m-%d") == "2024-12-31"


def test_column_names_are_sanitized_and_collision_free():
    assert propose_clean_names(["Customer ID", "customer-id", "Annual Income (k$)", "Spending Score (1-100)"]) == [
        "customer_id", "customer_id_2", "annual_income_k", "spending_score_1_100"]
    data = pd.DataFrame([[1, 2]], columns=["a", "a"])
    with pytest.raises(ValueError):
        rename_columns_by_position(data, ["same", "same"])
    assert rename_columns_by_position(data, ["first", "second"]).shape == (1, 2)


def test_safe_type_conversions_and_failure_retains_source():
    converted, success, failures = convert_series(pd.Series(["1", "2", None]), "Integer")
    assert converted.dtype.name == "Int64" and success == 2 and failures == 0
    unsafe, success, failures = convert_series(pd.Series(["1", "bad"]), "Integer")
    assert unsafe.tolist() == ["1", "bad"] and success == 1 and failures == 1
    boolean, _, failures = convert_series(pd.Series(["yes", "no"]), "Boolean")
    assert boolean.tolist() == [True, False] and failures == 0
    floating, _, failures = convert_series(pd.Series(["1.5", "2"]), "Float")
    assert floating.tolist() == [1.5, 2.0] and failures == 0
    strings, _, failures = convert_series(pd.Series([1, None]), "String")
    assert strings.iloc[0] == "1.0" and pd.isna(strings.iloc[1]) and failures == 0
    _, successes, failures = convert_series(pd.Series(["oops"]), "Float")
    assert successes == 0 and failures == 1
    dt, _, failures = convert_series(pd.Series(["31/12/2024"]), "Datetime", "%d/%m/%Y")
    assert dt.iloc[0].year == 2024 and failures == 0
    _, _, failures = convert_series(pd.Series(["01/02/2024"]), "Datetime")
    assert failures == 1


def test_validator_and_download_artifacts():
    data = pd.DataFrame({"value": [1.0, float("inf"), None], "name": ["a", "a", "b"]})
    checks, summary = validate_dataset(data)
    assert summary["total"] > 0 and summary["warnings"] > 0
    operations = [{"operation": "Missing values", "metrics": {"handled": 3}},
                  {"operation": "Duplicate removal", "metrics": {"removed": 2}}]
    report = build_report_text("sample.csv", data, data, operations, summary)
    assert "CleanSphere Cleaning Report" in report
    assert "Missing values handled: 3" in report and "Duplicate records removed: 2" in report
    csv = csv_bytes(data)
    assert csv.startswith(b"\xef\xbb\xbf")
    assert pd.read_csv(__import__("io").BytesIO(csv)).shape == data.shape
    excel = pd.read_excel(__import__("io").BytesIO(excel_bytes(data)))
    assert excel.shape == data.shape
    assert pdf_bytes(report).startswith(b"%PDF-1.4")
