from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Set


@dataclass(frozen=True)
class ArtifactRecord:
    artifact_id: str
    task_id: str
    expires_at: datetime
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class StaleDerivedRecord:
    artifact_id: str
    derived_keys: List[str]


class ArtifactStore:
    """In-memory artifact store with derived search/index retention hooks."""

    def __init__(self) -> None:
        self._artifacts: Dict[str, ArtifactRecord] = {}
        self._derived_index: Dict[str, Set[str]] = {}
        self._search_metadata: Dict[str, dict] = {}

    def put_artifact(self, record: ArtifactRecord) -> None:
        self._artifacts[record.artifact_id] = record

    def add_derived_index(self, artifact_id: str, index_key: str, metadata: dict | None = None) -> None:
        self._derived_index.setdefault(artifact_id, set()).add(index_key)
        self._search_metadata[index_key] = {"artifact_id": artifact_id, **(metadata or {})}

    def get_derived_keys(self, artifact_id: str) -> Set[str]:
        return set(self._derived_index.get(artifact_id, set()))

    def get_search_metadata(self, index_key: str) -> dict | None:
        metadata = self._search_metadata.get(index_key)
        return dict(metadata) if metadata is not None else None

    def delete_artifact(self, artifact_id: str) -> bool:
        removed = self._artifacts.pop(artifact_id, None) is not None
        self._delete_derived_records(artifact_id)
        return removed

    def apply_retention(self, now: datetime | None = None) -> List[str]:
        cutoff = now or datetime.now(timezone.utc)
        expired = [
            artifact_id
            for artifact_id, record in self._artifacts.items()
            if record.expires_at <= cutoff
        ]
        for artifact_id in expired:
            self.delete_artifact(artifact_id)
        return expired

    def reconcile_derived_records(self) -> List[StaleDerivedRecord]:
        stale = [
            StaleDerivedRecord(artifact_id, sorted(keys))
            for artifact_id, keys in self._derived_index.items()
            if artifact_id not in self._artifacts and keys
        ]
        for record in stale:
            self._delete_derived_records(record.artifact_id)
        return stale

    def _delete_derived_records(self, artifact_id: str) -> None:
        for index_key in self._derived_index.pop(artifact_id, set()):
            self._search_metadata.pop(index_key, None)
