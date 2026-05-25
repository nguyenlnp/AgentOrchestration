"""Identity lifecycle helpers for SCIM-backed token refresh."""

from __future__ import annotations

from dataclasses import dataclass, field
from time import time
from typing import Dict, Iterable, Optional, Set


class TokenRefreshRejected(ValueError):
    """Raised when an identity is not allowed to refresh credentials."""


@dataclass
class SessionRecord:
    session_id: str
    user_id: str
    token_ids: Set[str] = field(default_factory=set)
    active: bool = True


@dataclass
class DeprovisionMarker:
    user_id: str
    version: int
    recorded_at: float


class IdentityLifecycleStore:
    """Tracks SCIM deprovision markers and cached sessions in one place."""

    def __init__(self) -> None:
        self._sessions: Dict[str, SessionRecord] = {}
        self._token_to_session: Dict[str, str] = {}
        self._deprovisioned: Dict[str, DeprovisionMarker] = {}
        self._version = 0

    def register_session(
        self, session_id: str, user_id: str, token_ids: Optional[Iterable[str]] = None
    ) -> SessionRecord:
        record = SessionRecord(session_id=session_id, user_id=user_id, token_ids=set(token_ids or ()))
        self._sessions[session_id] = record
        for token_id in record.token_ids:
            self._token_to_session[token_id] = session_id
        return record

    def mark_deprovisioned(self, user_id: str, *, now: Optional[float] = None) -> DeprovisionMarker:
        """Record SCIM deprovisioning and revoke all cached access for the user."""
        self._version += 1
        marker = DeprovisionMarker(user_id=user_id, version=self._version, recorded_at=time() if now is None else now)
        self._deprovisioned[user_id] = marker

        for session in self._sessions.values():
            if session.user_id == user_id:
                session.active = False
                for token_id in session.token_ids:
                    self._token_to_session.pop(token_id, None)
        return marker

    def validate_token_refresh(self, user_id: str, session_id: str, token_id: str) -> None:
        """Fail closed if SCIM has deprovisioned the user or cache state is stale."""
        if user_id in self._deprovisioned:
            raise TokenRefreshRejected("user has been deprovisioned")

        session = self._sessions.get(session_id)
        if session is None or session.user_id != user_id or not session.active:
            raise TokenRefreshRejected("session is not active")

        if self._token_to_session.get(token_id) != session_id:
            raise TokenRefreshRejected("token has been revoked")

    def is_deprovisioned(self, user_id: str) -> bool:
        return user_id in self._deprovisioned
