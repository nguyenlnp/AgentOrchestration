from fastapi.testclient import TestClient

from src.api import routes
from src.api.server import create_app
from src.agent.registry import AgentRegistry


def make_client():
    routes.registry = AgentRegistry()
    return TestClient(create_app()), routes.registry


def auth_headers():
    return {"Authorization": "Bearer test-token"}


def test_batch_config_update_requires_authorization():
    client, registry = make_client()
    agent_id = registry.register("test-agent", "worker.processor")

    response = client.put(
        "/api/v2/agents/config/batch",
        json=[{"agent_id": agent_id, "config": {"safe": True}}],
    )

    assert response.status_code == 401
    agent = registry.get(agent_id)
    assert agent is not None
    assert agent["config"] == {}


def test_batch_config_update_rejects_malformed_request_without_mutation():
    client, registry = make_client()
    agent_id = registry.register("test-agent", "worker.processor")

    response = client.put(
        "/api/v2/agents/config/batch",
        headers=auth_headers(),
        json=[
            {"agent_id": agent_id, "config": {"safe": True}},
            {"agent_id": agent_id, "config": "invalid"},
        ],
    )

    assert response.status_code == 400
    agent = registry.get(agent_id)
    assert agent is not None
    assert agent["config"] == {}


def test_batch_config_update_rejects_unknown_agent_without_partial_success():
    client, registry = make_client()
    agent_id = registry.register("test-agent", "worker.processor")

    response = client.put(
        "/api/v2/agents/config/batch",
        headers=auth_headers(),
        json=[
            {"agent_id": agent_id, "config": {"safe": True}},
            {"agent_id": "missing-agent", "config": {"unsafe": True}},
        ],
    )

    assert response.status_code == 404
    agent = registry.get(agent_id)
    assert agent is not None
    assert agent["config"] == {}


def test_batch_config_update_applies_valid_request():
    client, registry = make_client()
    agent_id = registry.register("test-agent", "worker.processor")

    response = client.put(
        "/api/v2/agents/config/batch",
        headers=auth_headers(),
        json=[{"agent_id": agent_id, "config": {"safe": True}}],
    )

    assert response.status_code == 200
    assert response.json() == {"updates": [{"agent_id": agent_id, "status": "updated"}]}
    agent = registry.get(agent_id)
    assert agent is not None
    assert agent["config"] == {"safe": True}