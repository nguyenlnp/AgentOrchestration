import base64
import json

from src.api.middleware import validate_request_claims


def _token(claims):
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"Bearer {payload}"


def test_worker_auth_denies_stale_token_before_not_before_floor(monkeypatch):
    monkeypatch.setenv("WORKER_AUTH_TOKEN_NOT_BEFORE", "1000")
    allowed, reason = validate_request_claims(
        "/api/v2/workers/lease",
        _token({
            "sub": "worker-1",
            "iat": 999,
            "nbf": 900,
            "exp": 2000,
            "roles": ["worker"],
            "scopes": ["worker:request"],
            "workspace_id": "workspace-a",
        }),
        now=1500,
    )

    assert not allowed
    assert reason == "stale token denied"


def test_worker_auth_denies_revoked_anonymous_and_insufficient_scope(monkeypatch):
    monkeypatch.setenv("WORKER_AUTH_TOKEN_NOT_BEFORE", "0")
    base_claims = {
        "sub": "worker-1",
        "iat": 100,
        "nbf": 100,
        "exp": 2000,
        "roles": ["worker"],
        "scopes": ["worker:request"],
        "workspace_id": "workspace-a",
    }

    for override, expected_reason in [
        ({"revoked": True}, "revoked token denied"),
        ({"sub": "anonymous"}, "anonymous principal denied"),
        ({"scopes": ["agent:read"]}, "insufficient worker authorization"),
    ]:
        claims = {**base_claims, **override}
        allowed, reason = validate_request_claims("/api/v2/workers/lease", _token(claims), now=1500)
        assert not allowed
        assert reason == expected_reason


def test_worker_auth_allows_authorized_workspace_worker(monkeypatch):
    monkeypatch.setenv("WORKER_AUTH_TOKEN_NOT_BEFORE", "1000")
    allowed, reason = validate_request_claims(
        "/api/v2/workers/lease",
        _token({
            "sub": "worker-1",
            "iat": 1200,
            "nbf": 1100,
            "exp": 2000,
            "roles": ["worker"],
            "scope": "worker:request agent:read",
            "workspace_id": "workspace-a",
        }),
        now=1500,
    )

    assert allowed
    assert reason == "authorized"
