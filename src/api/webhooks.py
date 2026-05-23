"""Webhook subscription filtering and delivery helpers."""

from copy import deepcopy
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import uuid4

from fastapi import HTTPException

ALLOWED_FILTER_FIELDS: Set[str] = {"event_type", "agent_id", "workspace_id", "status"}
INTERNAL_EVENT_FIELDS: Set[str] = {"internal_metadata", "secret", "token", "api_key"}


class WebhookStore:
    def __init__(self):
        self.subscriptions: Dict[str, Dict[str, Any]] = {}
        self.deliveries: Dict[Tuple[str, str], Dict[str, Any]] = {}

    def create_subscription(self, workspace_id: str, target_url: str, filters: Dict[str, Any]) -> Dict[str, Any]:
        validate_filters(filters)
        subscription_id = str(uuid4())
        subscription = {
            "id": subscription_id,
            "workspace_id": workspace_id,
            "target_url": target_url,
            "filters": deepcopy(filters),
            "enabled": True,
        }
        self.subscriptions[subscription_id] = subscription
        return deepcopy(subscription)

    def disable_subscription(self, subscription_id: str, workspace_id: str) -> Dict[str, Any]:
        subscription = self.get_subscription(subscription_id, workspace_id)
        subscription["enabled"] = False
        return deepcopy(subscription)

    def get_subscription(self, subscription_id: str, workspace_id: str) -> Dict[str, Any]:
        subscription = self.subscriptions.get(subscription_id)
        if not subscription or subscription["workspace_id"] != workspace_id:
            raise HTTPException(status_code=404, detail="Webhook subscription not found")
        return subscription

    def record_delivery(
        self,
        subscription: Dict[str, Any],
        event_id: str,
        payload: Dict[str, Any],
        status: str,
    ) -> Dict[str, Any]:
        key = (subscription["id"], event_id)
        if key not in self.deliveries:
            self.deliveries[key] = {
                "subscription_id": subscription["id"],
                "event_id": event_id,
                "workspace_id": subscription["workspace_id"],
                "target_url": subscription["target_url"],
                "payload": public_payload(payload),
                "status": status,
                "attempts": 1,
            }
        else:
            self.deliveries[key]["attempts"] += 1
            self.deliveries[key]["status"] = status
        return deepcopy(self.deliveries[key])


webhook_store = WebhookStore()


def validate_filters(filters: Optional[Dict[str, Any]]) -> None:
    invalid = set((filters or {}).keys()) - ALLOWED_FILTER_FIELDS
    if invalid:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported webhook filter field(s): {', '.join(sorted(invalid))}",
        )


def public_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {key: deepcopy(value) for key, value in payload.items() if key not in INTERNAL_EVENT_FIELDS}


def matches_filters(subscription: Dict[str, Any], payload: Dict[str, Any]) -> bool:
    validate_filters(subscription.get("filters"))
    for field, expected in subscription.get("filters", {}).items():
        if payload.get(field) != expected:
            return False
    return True


def deliver_event(workspace_id: str, event_id: str, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    deliveries: List[Dict[str, Any]] = []
    for subscription in webhook_store.subscriptions.values():
        if subscription["workspace_id"] != workspace_id or not subscription["enabled"]:
            continue
        if matches_filters(subscription, payload):
            deliveries.append(webhook_store.record_delivery(subscription, event_id, payload, "delivered"))
    return deliveries
