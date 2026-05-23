"""Trace explorer query validation and lookup helpers."""

from typing import Any, Dict, List, Mapping, Optional

from fastapi import HTTPException

MAX_TRACE_FILTER_DEPTH = 4

_TRACE_ROWS = [
    {
        "trace_id": "trace-alpha",
        "workspace_id": "workspace-a",
        "service": "scheduler",
        "status": "ok",
        "duration_ms": 42,
    },
    {
        "trace_id": "trace-beta",
        "workspace_id": "workspace-b",
        "service": "executor",
        "status": "error",
        "duration_ms": 120,
    },
]


def _nested_depth(value: Any) -> int:
    if isinstance(value, Mapping):
        if not value:
            return 1
        return 1 + max(_nested_depth(item) for item in value.values())
    if isinstance(value, list):
        if not value:
            return 1
        return 1 + max(_nested_depth(item) for item in value)
    return 0


def validate_trace_filter(filters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if filters is None:
        return {}
    if not isinstance(filters, dict):
        raise HTTPException(status_code=400, detail="Trace filters must be an object")
    if _nested_depth(filters) > MAX_TRACE_FILTER_DEPTH:
        raise HTTPException(status_code=400, detail="Trace filter nesting is too deep")
    return filters


def query_traces(
    *,
    workspace_id: str,
    filters: Optional[Dict[str, Any]] = None,
    trace_rows: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    if not workspace_id:
        raise HTTPException(status_code=400, detail="workspace_id is required")

    safe_filters = validate_trace_filter(filters)
    rows = trace_rows if trace_rows is not None else _TRACE_ROWS
    scoped_rows = [row for row in rows if row.get("workspace_id") == workspace_id]

    for key, expected in safe_filters.items():
        if isinstance(expected, (dict, list)):
            raise HTTPException(status_code=400, detail="Trace filters must use scalar values")
        scoped_rows = [row for row in scoped_rows if row.get(key) == expected]

    return scoped_rows
