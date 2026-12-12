"""Read supported tabular files without changing the uploaded source."""

from pathlib import Path
from typing import BinaryIO

import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".xls", ".xlsx"}


class FileHandlerError(ValueError):
    """Raised when an uploaded dataset cannot be read safely."""


def read_dataset(file: BinaryIO, filename: str) -> pd.DataFrame:
    """Load a CSV or Excel upload into a DataFrame.

    The upload is only read; this function never writes to or replaces the source.
    Excel files with multiple sheets load their first worksheet.
    """
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise FileHandlerError(
            f"Unsupported file type '{suffix or '(no extension)'}'. Upload a CSV or Excel file (.csv, .xls, .xlsx)."
        )

    try:
        file.seek(0)
        if suffix == ".csv":
            # utf-8-sig handles common CSV exports that include a BOM.
            try:
                data = pd.read_csv(file, encoding="utf-8-sig")
            except UnicodeDecodeError:
                file.seek(0)
                data = pd.read_csv(file, encoding="latin-1")
        else:
            data = pd.read_excel(file)
    except (pd.errors.ParserError, UnicodeError, OSError, ValueError, ImportError) as exc:
        raise FileHandlerError(f"Could not read '{filename}': {exc}") from exc
    except Exception as exc:
        # Engines can report malformed workbooks with engine-specific exceptions.
        raise FileHandlerError(f"Could not read '{filename}'. Check that it is a valid CSV or Excel file.") from exc

    if data.empty and len(data.columns) == 0:
        raise FileHandlerError("The file contains no tabular data.")
    return data
