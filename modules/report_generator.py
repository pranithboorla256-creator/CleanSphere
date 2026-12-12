"""Build downloadable cleaned datasets and cleaning reports in memory."""

from datetime import datetime
from io import BytesIO

import pandas as pd


def build_report_text(filename: str, original: pd.DataFrame, final: pd.DataFrame,
                      operations: list[dict], validation: dict, timestamp: datetime | None = None) -> str:
    timestamp = timestamp or datetime.now().astimezone()
    lines = [
        "CleanSphere Cleaning Report", "=" * 28,
        f"Original dataset: {filename}",
        f"Execution timestamp: {timestamp.isoformat(timespec='seconds')}",
        f"Original dimensions: {original.shape[0]} rows × {original.shape[1]} columns",
        f"Final dimensions: {final.shape[0]} rows × {final.shape[1]} columns",
        f"Missing values remaining: {int(final.isna().sum().sum())}",
        f"Duplicate rows remaining: {int(final.duplicated().sum())}",
        f"Missing values handled: {_metric_total(operations, 'handled')}",
        f"Duplicate records removed: {_metric_total(operations, 'removed')}",
        f"Text values standardized: {_operation_total(operations, 'Text standardization', 'modified')}",
        f"Date values converted: {_operation_total(operations, 'Date conversion', 'converted')}",
        f"Column names modified: {_operation_total(operations, 'Column cleaning', 'modified')}",
        f"Data type conversions: {_operation_total(operations, 'Data type conversion', 'converted')}",
        f"Final data quality score: {validation.get('score', 0)}%", "", "Cleaning operations:",
    ]
    if operations:
        for index, item in enumerate(operations, start=1):
            status = " [UNDONE]" if item.get("undone", False) else ""
            lines.append(f"{index}.{status} {item.get('timestamp', '')} | {item.get('operation', 'Operation')} | "
                         f"{item.get('method', '')} | {item.get('details', '')}")
    else:
        lines.append("No cleaning operations applied.")
    lines += ["", "Validation results:", f"Total checks: {validation.get('total', 0)}",
              f"Passed: {validation.get('passed', 0)}", f"Failed: {validation.get('failed', 0)}",
              f"Warnings: {validation.get('warnings', 0)}"]
    return "\n".join(lines)


def _metric_total(operations: list[dict], metric: str) -> int:
    return sum(int(item.get("metrics", {}).get(metric, 0) or 0) for item in operations if not item.get("undone", False))


def _operation_total(operations: list[dict], operation: str, metric: str) -> int:
    return sum(int(item.get("metrics", {}).get(metric, 0) or 0) for item in operations
               if item.get("operation") == operation and not item.get("undone", False))


def csv_bytes(data: pd.DataFrame) -> bytes:
    return data.to_csv(index=False).encode("utf-8-sig")


def excel_bytes(data: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        data.to_excel(writer, index=False, sheet_name="Cleaned Data")
    return output.getvalue()


def log_csv_bytes(operations: list[dict]) -> bytes:
    return pd.DataFrame(operations).to_csv(index=False).encode("utf-8-sig")


def pdf_bytes(report: str) -> bytes:
    """Create a small multi-page PDF using standard-library PDF primitives."""
    import textwrap

    lines = [part for line in report.splitlines() for part in (textwrap.wrap(line, 90) or [""])]
    page_lines = [lines[i:i + 48] for i in range(0, len(lines), 48)] or [[]]
    objects: list[bytes] = []

    def add_object(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    catalog_id = add_object(b"")
    pages_id = add_object(b"")
    font_id = add_object(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_ids = []
    for page in page_lines:
        commands = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
        for line in page:
            safe = line.encode("ascii", "replace").decode("ascii")
            safe = safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.append(f"({safe}) Tj T*")
        commands.append("ET")
        stream = "\n".join(commands).encode("ascii")
        content_id = add_object(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
        page_id = add_object(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>".encode())
        page_ids.append(page_id)
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode()
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{' '.join(f'{item} 0 R' for item in page_ids)}] /Count {len(page_ids)} >>".encode()

    output = bytearray(b"%PDF-1.4\n%CleanSphere\n")
    offsets = [0]
    for index, body in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{index} 0 obj\n".encode() + body + b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size {len(offsets)} /Root {catalog_id} 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode())
    return bytes(output)
