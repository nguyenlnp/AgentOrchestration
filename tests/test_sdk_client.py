import pytest

from src.sdk.client import OrchestratorClient


class RecordingClient(OrchestratorClient):
    def __init__(self):
        super().__init__(base_url="https://example.test", api_key="test-key")
        self.last_request = None

    def _request(self, method, path, data=None):
        self.last_request = (method, path, data)
        return {"ok": True}


@pytest.mark.parametrize("blank_name", ["", "   ", "\t\n"])
def test_register_agent_rejects_blank_names(blank_name):
    client = RecordingClient()

    with pytest.raises(ValueError, match="agent name must not be blank"):
        client.register_agent(blank_name, "worker.processor")

    assert client.last_request is None


def test_register_agent_trims_name_before_posting():
    client = RecordingClient()

    response = client.register_agent("  test-agent  ", "worker.processor", {"enabled": True})

    assert response == {"ok": True}
    assert client.last_request == (
        "POST",
        "/agents",
        {
            "name": "test-agent",
            "agent_type": "worker.processor",
            "config": {"enabled": True},
        },
    )
