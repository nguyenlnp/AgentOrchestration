from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from src.api.server import create_app
from src.api.trace_explorer import query_traces


def test_query_traces_scopes_results_to_workspace():
    rows = [
        {"trace_id": "allowed", "workspace_id": "workspace-a", "service": "api"},
        {"trace_id": "blocked", "workspace_id": "workspace-b", "service": "api"},
    ]

    results = query_traces(
        workspace_id="workspace-a",
        filters={"service": "api"},
        trace_rows=rows,
    )

    assert [row["trace_id"] for row in results] == ["allowed"]


def test_query_traces_rejects_deep_filters_before_lookup():
    with pytest.raises(HTTPException) as exc_info:
        query_traces(
            workspace_id="workspace-a",
            filters={"a": {"b": {"c": {"d": {"e": "too-deep"}}}}},
            trace_rows=[],
        )

    assert exc_info.value.status_code == 400
    assert "nesting" in exc_info.value.detail


def test_trace_query_route_rejects_malformed_filters():
    client = TestClient(create_app())

    response = client.post(
        "/api/v2/traces/query",
        headers={"Authorization": "Bearer test-token"},
        json={"workspace_id": "workspace-a", "filters": ["not", "an", "object"]},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Trace filters must be an object"
