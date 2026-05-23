from fastapi.testclient import TestClient

from src.api.routes import streaming_updates
from src.api.server import create_app


def _client():
    streaming_updates.clear()
    return TestClient(create_app())


def test_streaming_updates_allow_matching_workspace_and_role():
    client = _client()
    streaming_updates.register_cursor(
        "cursor-1",
        workspace_id="workspace-a",
        role="reader",
        payload={"updates": [{"event": "started"}]},
    )

    response = client.get(
        "/api/v2/streaming/updates/cursor-1",
        headers={
            "Authorization": "Bearer test-token",
            "X-Workspace-Id": "workspace-a",
            "X-Active-Role": "reader",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"cursor_id": "cursor-1", "updates": [{"event": "started"}]}


def test_streaming_updates_reject_cross_workspace_without_extra_lookup():
    client = _client()
    streaming_updates.register_cursor("cursor-1", workspace_id="workspace-a", role="reader")

    response = client.get(
        "/api/v2/streaming/updates/cursor-1",
        headers={
            "Authorization": "Bearer test-token",
            "X-Workspace-Id": "workspace-b",
            "X-Active-Role": "reader",
        },
    )

    assert response.status_code == 403
    assert streaming_updates.lookup_count == 1


def test_streaming_updates_reject_malformed_context_before_lookup():
    client = _client()
    streaming_updates.register_cursor("cursor-1", workspace_id="workspace-a", role="reader")

    response = client.get(
        "/api/v2/streaming/updates/cursor-1",
        headers={"Authorization": "Bearer test-token", "X-Workspace-Id": "workspace-a"},
    )

    assert response.status_code == 400
    assert streaming_updates.lookup_count == 0
