from datetime import datetime, timezone

import pytest

from src.common.retention import (
    RetentionException,
    group_active_exceptions_by_owner,
    validate_retention_exceptions,
)


NOW = datetime(2026, 5, 22, tzinfo=timezone.utc)


def test_retention_exception_requires_owner_reason_expiration_and_review_date():
    exception = {
        "category": "artifact-logs",
        "owner": "",
        "reason": "incident hold",
        "expires_at": "2026-06-01T00:00:00Z",
        "review_date": "2026-05-25T00:00:00Z",
    }

    with pytest.raises(ValueError, match="owner"):
        validate_retention_exceptions([exception], now=NOW)


def test_expired_retention_exception_fails_governance_validation():
    exception = RetentionException(
        category="dataset",
        owner="data-governance@example.com",
        reason="legal hold",
        expires_at=datetime(2026, 5, 21, tzinfo=timezone.utc),
        review_date=datetime(2026, 5, 20, tzinfo=timezone.utc),
    )

    with pytest.raises(ValueError, match="expired"):
        validate_retention_exceptions([exception], now=NOW)


def test_active_retention_exception_report_groups_by_owner():
    grouped = group_active_exceptions_by_owner(
        [
            {
                "category": "artifact-logs",
                "owner": "alice@example.com",
                "reason": "customer investigation",
                "expires_at": "2026-06-01T00:00:00Z",
                "review_date": "2026-05-25T00:00:00Z",
            },
            {
                "category": "dataset",
                "owner": "alice@example.com",
                "reason": "audit sample",
                "expires_at": "2026-06-15T00:00:00Z",
                "review_date": "2026-05-30T00:00:00Z",
            },
            {
                "category": "trace-cache",
                "owner": "bob@example.com",
                "reason": "debugging",
                "expires_at": "2026-06-05T00:00:00Z",
                "review_date": "2026-05-28T00:00:00Z",
            },
        ],
        now=NOW,
    )

    assert sorted(grouped) == ["alice@example.com", "bob@example.com"]
    assert [item.category for item in grouped["alice@example.com"]] == ["artifact-logs", "dataset"]
    assert grouped["bob@example.com"][0].reason == "debugging"
