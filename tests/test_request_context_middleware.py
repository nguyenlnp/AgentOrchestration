from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.api.middleware import RequestContextMiddleware, get_request_context


def make_client(raise_server_exceptions=True):
    app = FastAPI()
    app.add_middleware(RequestContextMiddleware)

    @app.get("/context")
    async def context():
        return get_request_context()

    @app.get("/boom")
    async def boom():
        raise HTTPException(status_code=503, detail="boom")

    return TestClient(app, raise_server_exceptions=raise_server_exceptions)


def test_request_context_is_scoped_to_current_workspace_role_and_correlation_id():
    client = make_client()

    first = client.get(
        "/context",
        headers={
            "X-Workspace-ID": "workspace-a",
            "X-Role": "admin",
            "X-Correlation-ID": "tenant-a-correlation",
        },
    )
    second = client.get(
        "/context",
        headers={
            "X-Workspace-ID": "workspace-b",
            "X-Role": "viewer",
            "X-Correlation-ID": "tenant-b-correlation",
        },
    )

    assert first.status_code == 200
    assert first.json() == {
        "workspace_id": "workspace-a",
        "role": "admin",
        "correlation_id": "tenant-a-correlation",
    }
    assert first.headers["X-Correlation-ID"] == "tenant-a-correlation"
    assert second.status_code == 200
    assert second.json() == {
        "workspace_id": "workspace-b",
        "role": "viewer",
        "correlation_id": "tenant-b-correlation",
    }
    assert second.headers["X-Correlation-ID"] == "tenant-b-correlation"
    assert get_request_context() == {}


def test_request_context_rejects_partial_tenant_identity_without_leaking_state():
    client = make_client()

    response = client.get("/context", headers={"X-Workspace-ID": "workspace-a"})

    assert response.status_code == 400
    assert "X-Correlation-ID" not in response.headers
    assert get_request_context() == {}


def test_request_context_is_cleared_after_exception_response():
    client = make_client(raise_server_exceptions=False)

    response = client.get(
        "/boom",
        headers={
            "X-Workspace-ID": "workspace-a",
            "X-Role": "admin",
            "X-Correlation-ID": "error-correlation",
        },
    )

    assert response.status_code == 503
    assert response.headers["X-Correlation-ID"] == "error-correlation"
    assert get_request_context() == {}
