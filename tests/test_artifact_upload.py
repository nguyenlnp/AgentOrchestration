from fastapi.testclient import TestClient

from src.api.artifacts import clear_artifacts, get_artifact
from src.api.server import create_app


def make_client(monkeypatch, max_body_bytes="8"):
    monkeypatch.setenv("MAX_ARTIFACT_BODY_BYTES", max_body_bytes)
    clear_artifacts()
    return TestClient(create_app())


def test_artifact_upload_authorized(monkeypatch):
    client = make_client(monkeypatch)

    response = client.post(
        "/api/v2/artifacts/report/upload",
        content=b"12345678",
        headers={"Authorization": "Bearer test-token", "Content-Type": "application/octet-stream"},
    )

    assert response.status_code == 200
    assert response.json() == {"artifact_id": "report", "size": 8, "status": "ingested"}
    assert get_artifact("report") == b"12345678"


def test_artifact_upload_unauthorized_fails_before_ingestion(monkeypatch):
    client = make_client(monkeypatch)

    response = client.post(
        "/api/v2/artifacts/report/upload",
        content=b"12345678",
        headers={"Content-Type": "application/octet-stream"},
    )

    assert response.status_code == 401
    assert get_artifact("report") is None


def test_artifact_upload_malformed_empty_body_fails_before_ingestion(monkeypatch):
    client = make_client(monkeypatch)

    response = client.post(
        "/api/v2/artifacts/report/upload",
        content=b"",
        headers={"Authorization": "Bearer test-token", "Content-Type": "application/octet-stream"},
    )

    assert response.status_code == 400
    assert get_artifact("report") is None


def test_artifact_upload_oversized_body_fails_before_ingestion(monkeypatch):
    client = make_client(monkeypatch)

    response = client.post(
        "/api/v2/artifacts/report/upload",
        content=b"123456789",
        headers={"Authorization": "Bearer test-token", "Content-Type": "application/octet-stream"},
    )

    assert response.status_code == 413
    assert get_artifact("report") is None
