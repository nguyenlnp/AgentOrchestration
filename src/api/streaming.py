"""Workspace-scoped streaming cursor validation."""

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class StreamingCursor:
    cursor_id: str
    workspace_id: str
    role: str
    payload: Dict


class CursorAccessError(ValueError):
    """Raised when a cursor cannot be used by the current caller."""


class StreamingUpdateService:
    def __init__(self):
        self._cursors: Dict[str, StreamingCursor] = {}
        self.lookup_count = 0

    def register_cursor(self, cursor_id: str, workspace_id: str, role: str, payload: Optional[Dict] = None) -> None:
        self._cursors[cursor_id] = StreamingCursor(
            cursor_id=cursor_id,
            workspace_id=workspace_id,
            role=role,
            payload=payload or {},
        )

    def clear(self) -> None:
        self._cursors.clear()
        self.lookup_count = 0

    def get_updates(self, cursor_id: str, workspace_id: str, role: str) -> Dict:
        if not cursor_id or not workspace_id or not role:
            raise CursorAccessError("cursor_id, workspace_id, and role are required")

        cursor = self._cursors.get(cursor_id)
        self.lookup_count += 1
        if cursor is None:
            raise KeyError(cursor_id)
        if cursor.workspace_id != workspace_id or cursor.role != role:
            raise CursorAccessError("cursor does not belong to the caller")
        return {"cursor_id": cursor.cursor_id, "updates": cursor.payload.get("updates", [])}
