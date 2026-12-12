"""Small pure helpers for committing and undoing working-copy operations."""

from datetime import datetime
import pandas as pd


def commit_operation(working: pd.DataFrame, pending: pd.DataFrame, log: dict,
                    timestamp: datetime | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return a prior snapshot, isolated new working copy, and a log entry."""
    timestamp = timestamp or datetime.now().astimezone()
    snapshot = working.copy(deep=True)
    cleaned = pending.copy(deep=True)
    details = ", ".join(f"{key}: {value}" for key, value in log.items()
                         if key not in {"operation", "method", "columns"})
    metrics = {key: value for key, value in log.items()
               if key not in {"operation", "method", "columns"} and isinstance(value, (int, float))}
    entry = {
        "timestamp": timestamp.isoformat(timespec="seconds"),
        "operation": log.get("operation", "Cleaning"),
        "method": log.get("method", ""),
        "columns": ", ".join(map(str, log.get("columns", []))),
        "details": details or f"Rows {snapshot.shape[0]} → {cleaned.shape[0]}; columns {snapshot.shape[1]} → {cleaned.shape[1]}",
        "metrics": metrics,
    }
    return snapshot, cleaned, entry


def undo_operation(undo_stack: list[pd.DataFrame], cleaning_log: list[dict],
                   timestamp: datetime | None = None) -> tuple[pd.DataFrame, list[pd.DataFrame], list[dict]]:
    """Restore the previous snapshot and mark its corresponding log entry undone."""
    if not undo_stack:
        raise ValueError("There is no cleaning operation to undo.")
    timestamp = timestamp or datetime.now().astimezone()
    restored = undo_stack[-1].copy(deep=True)
    remaining = undo_stack[:-1]
    updated_log = [dict(item) for item in cleaning_log]
    for operation in reversed(updated_log):
        if operation.get("operation") != "Undo" and not operation.get("undone", False):
            operation["undone"] = True
            break
    updated_log.append({
        "timestamp": timestamp.isoformat(timespec="seconds"),
        "operation": "Undo", "method": "Restore previous working copy",
        "details": f"Restored {restored.shape[0]} rows × {restored.shape[1]} columns",
    })
    return restored, remaining, updated_log
