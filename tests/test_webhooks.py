import pytest

from src.api.webhooks import WebhookRegistry, shape_public_payload


def test_payload_shaping_removes_internal_metadata_recursively():
    payload = {
        "event_id": "evt_1",
        "run_metadata": {"worker": "internal"},
        "public": {"value": 1, "trace_id": "abc", "items": [{"token": "secret", "name": "ok"}]},
        "_debug": "hidden",
    }

    assert shape_public_payload(payload) == {
        "event_id": "evt_1",
        "public": {"value": 1, "items": [{"name": "ok"}]},
    }


def test_valid_delivery_shapes_payload_and_is_idempotent_for_retries():
    registry = WebhookRegistry()
    endpoint = registry.register("ws_1", "https://example.test/hook", ["task.completed"])
    payload = {"task_id": "task_1", "status": "done", "internal_metadata": {"run_id": "r1"}}

    first = registry.deliver(endpoint["id"], "ws_1", "task.completed", payload)
    retry = registry.deliver(endpoint["id"], "ws_1", "task.completed", payload)

    assert retry["delivery_id"] == first["delivery_id"]
    assert first["payload"] == {"task_id": "task_1", "status": "done"}


def test_delivery_rejects_wrong_workspace_and_disabled_endpoint():
    registry = WebhookRegistry()
    endpoint = registry.register("ws_1", "https://example.test/hook", ["task.completed"])

    with pytest.raises(ValueError):
        registry.deliver(endpoint["id"], "ws_2", "task.completed", {"ok": True})

    assert registry.set_enabled(endpoint["id"], "ws_1", False)
    with pytest.raises(ValueError):
        registry.deliver(endpoint["id"], "ws_1", "task.completed", {"ok": True})


def test_rotated_endpoint_gets_new_idempotency_scope():
    registry = WebhookRegistry()
    endpoint = registry.register("ws_1", "https://example.test/hook", ["*"])

    first = registry.deliver(endpoint["id"], "ws_1", "anything", {"ok": True})
    assert registry.rotate(endpoint["id"], "ws_1")
    after_rotation = registry.deliver(endpoint["id"], "ws_1", "anything", {"ok": True})

    assert after_rotation["delivery_id"] != first["delivery_id"]
