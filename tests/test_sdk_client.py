import pytest

from src.sdk.client import OrchestratorClient


def test_client_rejects_missing_api_key(monkeypatch):
    monkeypatch.delenv("AO_API_KEY", raising=False)

    with pytest.raises(ValueError, match="AO_API_KEY"):
        OrchestratorClient(base_url="https://example.test")


def test_client_rejects_blank_api_key(monkeypatch):
    monkeypatch.setenv("AO_API_KEY", "   ")

    with pytest.raises(ValueError, match="api_key"):
        OrchestratorClient(base_url="https://example.test")


def test_client_keeps_explicit_api_key(monkeypatch):
    monkeypatch.delenv("AO_API_KEY", raising=False)

    client = OrchestratorClient(base_url="https://example.test", api_key="secret-token")

    assert client.api_key == "secret-token"
