import pytest

from src.sdk.client import OrchestratorClient


def test_register_agent_rejects_blank_name_without_request(monkeypatch):
    client = OrchestratorClient(base_url="https://example.test", api_key="test-key")

    def fail_request(*args, **kwargs):
        raise AssertionError("blank agent names should fail before POST")

    monkeypatch.setattr(client, "_request", fail_request)

    with pytest.raises(ValueError, match="non-blank"):
        client.register_agent("   ", "worker.processor")


def test_register_agent_strips_name_before_post(monkeypatch):
    client = OrchestratorClient(base_url="https://example.test", api_key="test-key")
    captured = {}

    def capture_request(method, path, data=None):
        captured.update({"method": method, "path": path, "data": data})
        return {"ok": True}

    monkeypatch.setattr(client, "_request", capture_request)

    assert client.register_agent("  test-agent  ", "worker.processor") == {"ok": True}
    assert captured == {
        "method": "POST",
        "path": "/agents",
        "data": {
            "name": "test-agent",
            "agent_type": "worker.processor",
            "config": {},
        },
    }