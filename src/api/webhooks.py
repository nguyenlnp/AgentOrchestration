"""Webhook endpoint registration and payload shaping."""

import hashlib
import json
from copy import deepcopy
from typing import Any, Dict, List, Optional
from uuid import uuid4

INTERNAL_FIELDS = {
    "internal_metadata",
    "run_metadata",
    "runner_ip",
    "trace_id",
    "debug_context",
    "secret",
    "token",
}


class WebhookRegistry:
    def __init__(self):
        self._endpoints: Dict[str, Dict[str, Any]] = {}
        self._deliveries: Dict[str, Dict[str, Any]] = {}

    def register(self, workspace_id: str, url: str, events: List[str], enabled: bool = True) -> Dict[str, Any]:
        if not workspace_id or not url.startswith(("https://", "http://")):
            raise ValueError("workspace_id and a valid url are required")
        endpoint = {
            "id": str(uuid4()),
            "workspace_id": workspace_id,
            "url": url,
            "events": list(events or ["*"]),
            "enabled": enabled,
            "version": 1,
        }
        self._endpoints[endpoint["id"]] = endpoint
        return deepcopy(endpoint)

    def rotate(self, endpoint_id: str, workspace_id: str) -> bool:
        endpoint = self._endpoint_for_workspace(endpoint_id, workspace_id)
        if not endpoint:
            return False
        endpoint["version"] += 1
        return True

    def set_enabled(self, endpoint_id: str, workspace_id: str, enabled: bool) -> bool:
        endpoint = self._endpoint_for_workspace(endpoint_id, workspace_id)
        if not endpoint:
            return False
        endpoint["enabled"] = enabled
        return True

    def deliver(self, endpoint_id: str, workspace_id: str, event: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        endpoint = self._endpoint_for_workspace(endpoint_id, workspace_id)
        if not endpoint or not endpoint["enabled"]:
            raise ValueError("endpoint is not available for this workspace")
        if "*" not in endpoint["events"] and event not in endpoint["events"]:
            raise ValueError("endpoint is not subscribed to this event")

        shaped_payload = shape_public_payload(payload)
        key = self._delivery_key(endpoint, event, shaped_payload)
        if key not in self._deliveries:
            self._deliveries[key] = {
                "delivery_id": str(uuid4()),
                "endpoint_id": endpoint_id,
                "workspace_id": workspace_id,
                "event": event,
                "payload": shaped_payload,
                "status": "queued",
            }
        return deepcopy(self._deliveries[key])

    def _endpoint_for_workspace(self, endpoint_id: str, workspace_id: str) -> Optional[Dict[str, Any]]:
        endpoint = self._endpoints.get(endpoint_id)
        if not endpoint or endpoint["workspace_id"] != workspace_id:
            return None
        return endpoint

    @staticmethod
    def _delivery_key(endpoint: Dict[str, Any], event: str, payload: Dict[str, Any]) -> str:
        body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
        return f"{endpoint['id']}:{endpoint['version']}:{event}:{digest}"


def shape_public_payload(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: shape_public_payload(item)
            for key, item in value.items()
            if key not in INTERNAL_FIELDS and not key.startswith("_")
        }
    if isinstance(value, list):
        return [shape_public_payload(item) for item in value]
    return value
