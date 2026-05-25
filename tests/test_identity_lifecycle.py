import pytest

from src.api.identity import IdentityLifecycleStore, TokenRefreshRejected


def test_deprovisioned_user_cannot_refresh_with_cached_session():
    store = IdentityLifecycleStore()
    store.register_session("session-1", "user-1", ["token-1"])

    store.mark_deprovisioned("user-1", now=123.0)

    with pytest.raises(TokenRefreshRejected, match="deprovisioned"):
        store.validate_token_refresh("user-1", "session-1", "token-1")


def test_scim_deprovision_revokes_existing_sessions_and_tokens():
    store = IdentityLifecycleStore()
    session = store.register_session("session-1", "user-1", ["token-1", "token-2"])
    store.register_session("session-2", "user-2", ["token-3"])

    marker = store.mark_deprovisioned("user-1", now=456.0)

    assert marker.user_id == "user-1"
    assert marker.recorded_at == 456.0
    assert session.active is False
    with pytest.raises(TokenRefreshRejected, match="revoked|active|deprovisioned"):
        store.validate_token_refresh("user-1", "session-1", "token-2")
    store.validate_token_refresh("user-2", "session-2", "token-3")


def test_repeated_deprovision_events_remain_idempotent_for_refresh_rejection():
    store = IdentityLifecycleStore()
    store.register_session("session-1", "user-1", ["token-1"])

    first = store.mark_deprovisioned("user-1", now=1.0)
    second = store.mark_deprovisioned("user-1", now=2.0)

    assert second.version > first.version
    assert store.is_deprovisioned("user-1") is True
    with pytest.raises(TokenRefreshRejected):
        store.validate_token_refresh("user-1", "session-1", "token-1")
