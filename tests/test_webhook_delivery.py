import pytest

from src.api.webhook_delivery import (
    DeliveryStore,
    WebhookDeliveryError,
    WebhookEndpoint,
    deliver_webhook_test,
)


def endpoint(**overrides):
    values = {
        "endpoint_id": "endpoint-1",
        "workspace_id": "workspace-a",
        "url": "https://example.test/webhook",
        "secret": "test-secret",
        "enabled": True,
    }
    values.update(overrides)
    return WebhookEndpoint(**values)


def test_valid_test_delivery_is_recorded_without_internal_fields():
    store = DeliveryStore()

    record = deliver_webhook_test(
        endpoint=endpoint(),
        workspace_id="workspace-a",
        payload={"event": "ping", "secret": "hidden", "internal_headers": {"x": "y"}},
        idempotency_key="delivery-1",
        store=store,
    )

    assert record["status"] == "queued"
    assert record["payload"] == {"event": "ping"}
    assert "test-secret" not in repr(record)
    assert record["secret_fingerprint"]


def test_rejects_real_secret_before_delivery_record_is_created():
    store = DeliveryStore()

    with pytest.raises(WebhookDeliveryError, match="production webhook secret"):
        deliver_webhook_test(
            endpoint=endpoint(secret="whsec_live_12345678901234567890"),
            workspace_id="workspace-a",
            payload={"event": "ping"},
            idempotency_key="delivery-1",
            store=store,
        )

    assert store.records == {}


def test_retry_with_same_idempotency_key_returns_original_record():
    store = DeliveryStore()
    first = deliver_webhook_test(
        endpoint=endpoint(),
        workspace_id="workspace-a",
        payload={"event": "first"},
        idempotency_key="delivery-1",
        store=store,
    )

    second = deliver_webhook_test(
        endpoint=endpoint(),
        workspace_id="workspace-a",
        payload={"event": "second"},
        idempotency_key="delivery-1",
        store=store,
    )

    assert second == first
    assert second["payload"] == {"event": "first"}


def test_rejects_workspace_mismatch_disabled_and_rotated_endpoints():
    store = DeliveryStore()

    with pytest.raises(WebhookDeliveryError, match="workspace"):
        deliver_webhook_test(
            endpoint=endpoint(workspace_id="workspace-b"),
            workspace_id="workspace-a",
            payload={"event": "ping"},
            idempotency_key="delivery-1",
            store=store,
        )

    with pytest.raises(WebhookDeliveryError, match="disabled"):
        deliver_webhook_test(
            endpoint=endpoint(enabled=False),
            workspace_id="workspace-a",
            payload={"event": "ping"},
            idempotency_key="delivery-2",
            store=store,
        )

    with pytest.raises(WebhookDeliveryError, match="rotated"):
        deliver_webhook_test(
            endpoint=endpoint(),
            workspace_id="workspace-a",
            payload={"event": "ping"},
            idempotency_key="delivery-3",
            store=store,
            rotated_endpoint_ids={"endpoint-1"},
        )

    assert store.records == {}
