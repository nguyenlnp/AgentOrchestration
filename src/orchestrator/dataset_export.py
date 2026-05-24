from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable


@dataclass(frozen=True)
class WorkspaceConsent:
    workspace_id: str
    allowed_purposes: frozenset[str]
    opted_out_at: datetime | None = None

    @classmethod
    def from_record(cls, record: dict) -> "WorkspaceConsent":
        purposes = record.get("allowed_purposes", ())
        return cls(
            workspace_id=record["workspace_id"],
            allowed_purposes=frozenset(purposes),
            opted_out_at=record.get("opted_out_at"),
        )

    def permits(self, purpose: str, selection_time: datetime) -> bool:
        return purpose in self.allowed_purposes and (
            self.opted_out_at is None or self.opted_out_at > selection_time
        )


def select_dataset_records(
    task_records: Iterable[dict],
    workspace_consents: Iterable[WorkspaceConsent | dict],
    *,
    purpose: str,
    selection_time: datetime | None = None,
) -> tuple[list[dict], dict]:
    """Select exportable task records and return a manifest with consent criteria."""
    selected_at = selection_time or datetime.now(timezone.utc)
    consent_by_workspace = {
        consent.workspace_id: consent
        for consent in (
            item if isinstance(item, WorkspaceConsent) else WorkspaceConsent.from_record(item)
            for item in workspace_consents
        )
    }

    selected: list[dict] = []
    for record in task_records:
        workspace_id = record.get("workspace_id")
        if not isinstance(workspace_id, str):
            continue
        consent = consent_by_workspace.get(workspace_id)
        if consent and consent.permits(purpose, selected_at):
            selected.append(record)

    manifest = {
        "purpose": purpose,
        "consent_criteria": {
            "required_allowed_purpose": purpose,
            "exclude_missing_consent": True,
            "exclude_opted_out_before_selection": True,
        },
        "selection_time": selected_at.isoformat(),
        "selected_record_count": len(selected),
    }
    return selected, manifest
