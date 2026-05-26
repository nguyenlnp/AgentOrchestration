from datetime import datetime, timedelta, timezone

from src.orchestrator.artifact_storage import ArtifactRecord, ArtifactStore


def test_deleting_artifact_removes_derived_index_and_search_metadata():
    store = ArtifactStore()
    record = ArtifactRecord(
        artifact_id="artifact-1",
        task_id="task-1",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    store.put_artifact(record)
    store.add_derived_index("artifact-1", "search:task-1", {"term": "deploy"})

    assert store.delete_artifact("artifact-1")

    assert store.get_derived_keys("artifact-1") == set()
    assert store.get_search_metadata("search:task-1") is None


def test_retention_cascades_to_derived_records_for_expired_artifacts():
    now = datetime.now(timezone.utc)
    store = ArtifactStore()
    store.put_artifact(ArtifactRecord("expired", "task-1", now - timedelta(seconds=1)))
    store.put_artifact(ArtifactRecord("active", "task-2", now + timedelta(days=1)))
    store.add_derived_index("expired", "search:expired")
    store.add_derived_index("active", "search:active")

    assert store.apply_retention(now) == ["expired"]

    assert store.get_search_metadata("search:expired") is None
    assert store.get_search_metadata("search:active") == {"artifact_id": "active"}


def test_reconcile_reports_and_removes_stale_derived_records():
    store = ArtifactStore()
    store.add_derived_index("missing-artifact", "search:stale", {"field": "value"})

    stale = store.reconcile_derived_records()

    assert len(stale) == 1
    assert stale[0].artifact_id == "missing-artifact"
    assert stale[0].derived_keys == ["search:stale"]
    assert store.get_derived_keys("missing-artifact") == set()
    assert store.get_search_metadata("search:stale") is None
