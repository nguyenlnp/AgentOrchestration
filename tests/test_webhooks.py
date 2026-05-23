from fastapi.testclient import TestClient

from src.api.server import create_app
from src.api.webhooks import webhook_store

AUTH_HEADERS = {"Authorization": "Bearer test-token"}


def setup_function():
    webhook_store.subscriptions.clear()
    webhook_store.deliveries.clear()


def test_delivers_matching_subscription_without_internal_fields():
    client = TestClient(create_app())
    response = client.post(
        "/api/v2/webhooks/subscriptions",
        json={
            "workspace_id": "workspace-a",
            "target_url": "https://example.test/hook",
            "filters": {"event_type": "agent.completed", "status": "success"},
        },
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 200

    delivery = client.post(
        "/api/v2/webhooks/deliveries",
        json={
            "workspace_id": "workspace-a",
            "event_id": "evt-1",
            "payload": {
                "event_type": "agent.completed",
                "status": "success",
                "internal_metadata": {"queue": "private"},
            },
        },
        headers=AUTH_HEADERS,
    )

    assert delivery.status_code == 200
    deliveries = delivery.json()["deliveries"]
    assert len(deliveries) == 1
    assert deliveries[0]["payload"] == {"event_type": "agent.completed", "status": "success"}


def test_rejects_subscription_filters_for_internal_fields():
    client = TestClient(create_app())
    response = client.post(
        "/api/v2/webhooks/subscriptions",
        json={
            "workspace_id": "workspace-a",
            "target_url": "https://example.test/hook",
            "filters": {"internal_metadata": "private"},
        },
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422
    assert "internal_metadata" in response.json()["detail"]
    assert webhook_store.subscriptions == {}


def test_delivery_retry_is_idempotent():
    client = TestClient(create_app())
    subscription = client.post(
        "/api/v2/webhooks/subscriptions",
        json={
            "workspace_id": "workspace-a",
            "target_url": "https://example.test/hook",
            "filters": {"event_type": "agent.completed"},
        },
        headers=AUTH_HEADERS,
    ).json()

    payload = {
        "workspace_id": "workspace-a",
        "event_id": "evt-1",
        "payload": {"event_type": "agent.completed"},
    }
    first = client.post("/api/v2/webhooks/deliveries", json=payload, headers=AUTH_HEADERS).json()["deliveries"][0]
    second = client.post("/api/v2/webhooks/deliveries", json=payload, headers=AUTH_HEADERS).json()["deliveries"][0]

    assert first["subscription_id"] == subscription["id"]
    assert second["attempts"] == 2
    assert len(webhook_store.deliveries) == 1


def test_delivery_respects_workspace_isolation_and_disabled_endpoints():
    client = TestClient(create_app())
    subscription = client.post(
        "/api/v2/webhooks/subscriptions",
        json={
            "workspace_id": "workspace-a",
            "target_url": "https://example.test/hook",
            "filters": {"event_type": "agent.completed"},
        },
        headers=AUTH_HEADERS,
    ).json()

    wrong_workspace = client.post(
        "/api/v2/webhooks/deliveries",
        json={
            "workspace_id": "workspace-b",
            "event_id": "evt-1",
            "payload": {"event_type": "agent.completed"},
        },
        headers=AUTH_HEADERS,
    )
    assert wrong_workspace.json()["deliveries"] == []

    client.post(
        f"/api/v2/webhooks/subscriptions/{subscription['id']}/disable",
        params={"workspace_id": "workspace-a"},
        headers=AUTH_HEADERS,
    )
    disabled = client.post(
        "/api/v2/webhooks/deliveries",
        json={
            "workspace_id": "workspace-a",
            "event_id": "evt-2",
            "payload": {"event_type": "agent.completed"},
        },
        headers=AUTH_HEADERS,
    )
    assert disabled.json()["deliveries"] == []
