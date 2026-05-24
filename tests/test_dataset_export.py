from datetime import datetime, timezone

from src.orchestrator.dataset_export import WorkspaceConsent, select_dataset_records


def test_dataset_export_excludes_missing_and_unconsented_workspaces():
    selection_time = datetime(2026, 5, 24, 12, tzinfo=timezone.utc)
    records = [
        {"id": "task-1", "workspace_id": "workspace-a"},
        {"id": "task-2", "workspace_id": "workspace-b"},
        {"id": "task-3", "workspace_id": "workspace-c"},
    ]
    consents = [
        WorkspaceConsent("workspace-a", frozenset({"training"})),
        WorkspaceConsent("workspace-b", frozenset({"evaluation"})),
    ]

    selected, manifest = select_dataset_records(
        records,
        consents,
        purpose="training",
        selection_time=selection_time,
    )

    assert selected == [{"id": "task-1", "workspace_id": "workspace-a"}]
    assert manifest["purpose"] == "training"
    assert manifest["consent_criteria"]["required_allowed_purpose"] == "training"
    assert manifest["consent_criteria"]["exclude_missing_consent"] is True
    assert manifest["selection_time"] == "2026-05-24T12:00:00+00:00"
    assert manifest["selected_record_count"] == 1


def test_dataset_export_respects_opt_out_before_scheduled_selection():
    selection_time = datetime(2026, 5, 24, 12, tzinfo=timezone.utc)
    records = [
        {"id": "old-choice", "workspace_id": "workspace-a"},
        {"id": "still-valid", "workspace_id": "workspace-b"},
    ]
    consents = [
        WorkspaceConsent(
            "workspace-a",
            frozenset({"training"}),
            opted_out_at=datetime(2026, 5, 24, 11, 59, tzinfo=timezone.utc),
        ),
        WorkspaceConsent(
            "workspace-b",
            frozenset({"training"}),
            opted_out_at=datetime(2026, 5, 24, 12, 1, tzinfo=timezone.utc),
        ),
    ]

    selected, manifest = select_dataset_records(
        records,
        consents,
        purpose="training",
        selection_time=selection_time,
    )

    assert selected == [{"id": "still-valid", "workspace_id": "workspace-b"}]
    assert manifest["consent_criteria"]["exclude_opted_out_before_selection"] is True
