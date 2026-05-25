"""Helpers for safe webhook test delivery."""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any, Dict, Mapping, MutableMapping, Optional, Set, Tuple
from uuid import uuid4


class WebhookDeliveryError(ValueError):
    """Raised when a webhook test delivery must fail closed."""


@dataclass(frozen=True)
class WebhookEndpoint:
    """Webhook endpoint registration data used by the delivery guard."""

    endpoint_id: str
    workspace_id: str
    url: str
    secret: str
    enabled: bool = True
    version: int = 1


@dataclass
class DeliveryStore:
    """In-memory idempotency store for webhook test deliveries."""

    records: MutableMapping[Tuple[str, str, str], Dict[str, Any]] = field(default_factory=dict)

    def get(self, workspace_id: str, endpoint_id: str, idempotency_key: str) -> Optional[Dict[str, Any]]:
        return self.records.get((workspace_id, endpoint_id, idempotency_key))

    def save(self, workspace_id: str, endpoint_id: str, idempotency_key: str, record: Dict[str, Any]) -> Dict[str, Any]:
        key = (workspace_id, endpoint_id, idempotency_key)
        if key in self.records:
            return self.records[key]
        self.records[key] = dict(record)
        return self.records[key]


_SECRET_FIELD_NAMES: Set[str] = {"secret", "token", "api_key", "apikey", "password", "authorization"}
_INTERNAL_FIELD_NAMES: Set[str] = {"internal_headers", "debug", "trace", "secret", "token"}


def _looks_like_real_secret(value: str) -> bool:
    lowered = value.lower()
    test_markers = ("test", "dummy", "fake", "sample", "example")
    if any(marker in lowered for marker in test_markers):
        return False
    return len(value) >= 20 or lowered.startswith(("whsec_", "sk_", "ghp_", "gho_"))


def _redact_payload(payload: Mapping[str, Any]) -> Dict[str, Any]:
    public: Dict[str, Any] = {}
    for key, value in payload.items():
        normalized = key.lower().replace("-", "_")
        if normalized in _INTERNAL_FIELD_NAMES or normalized in _SECRET_FIELD_NAMES:
            continue
        public[key] = value
    return public


def deliver_webhook_test(
    *,
    endpoint: WebhookEndpoint,
    workspace_id: str,
    payload: Mapping[str, Any],
    idempotency_key: str,
    store: DeliveryStore,
    rotated_endpoint_ids: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Validate and record a webhook test delivery without exposing real secrets."""

    if endpoint.workspace_id != workspace_id:
        raise WebhookDeliveryError("endpoint does not belong to this workspace")
    if not endpoint.enabled:
        raise WebhookDeliveryError("endpoint is disabled")
    if rotated_endpoint_ids and endpoint.endpoint_id in rotated_endpoint_ids:
        raise WebhookDeliveryError("endpoint secret was rotated; reselect the endpoint")
    if not idempotency_key:
        raise WebhookDeliveryError("idempotency key is required")
    if _looks_like_real_secret(endpoint.secret):
        raise WebhookDeliveryError("test delivery cannot use a production webhook secret")

    previous = store.get(workspace_id, endpoint.endpoint_id, idempotency_key)
    if previous:
        return previous

    public_payload = _redact_payload(payload)
    record = {
        "delivery_id": str(uuid4()),
        "endpoint_id": endpoint.endpoint_id,
        "workspace_id": workspace_id,
        "url": endpoint.url,
        "payload": public_payload,
        "secret_fingerprint": sha256(endpoint.secret.encode("utf-8")).hexdigest()[:12],
        "status": "queued",
    }
    return store.save(workspace_id, endpoint.endpoint_id, idempotency_key, record)
