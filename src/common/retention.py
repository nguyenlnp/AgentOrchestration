"""Retention exception governance helpers."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Mapping


@dataclass(frozen=True)
class RetentionException:
    """Temporary retention exception with accountable governance metadata."""

    category: str
    owner: str
    reason: str
    expires_at: datetime
    review_date: datetime

    def validate(self, *, now: datetime | None = None) -> None:
        if not self.category.strip():
            raise ValueError("retention exception category is required")
        if not self.owner.strip():
            raise ValueError("retention exception owner is required")
        if not self.reason.strip():
            raise ValueError("retention exception reason is required")

        now = _as_aware_utc(now or datetime.now(timezone.utc))
        expires_at = _as_aware_utc(self.expires_at)
        review_date = _as_aware_utc(self.review_date)

        if expires_at <= now:
            raise ValueError("retention exception has expired")
        if review_date > expires_at:
            raise ValueError("retention exception review date must not follow expiration")

    @classmethod
    def from_mapping(cls, data: Mapping[str, object]) -> "RetentionException":
        return cls(
            category=str(data.get("category", "")),
            owner=str(data.get("owner", "")),
            reason=str(data.get("reason", "")),
            expires_at=_parse_datetime(data.get("expires_at")),
            review_date=_parse_datetime(data.get("review_date")),
        )


def validate_retention_exceptions(
    exceptions: Iterable[RetentionException | Mapping[str, object]],
    *,
    now: datetime | None = None,
) -> List[RetentionException]:
    validated = []
    for exception in exceptions:
        item = exception if isinstance(exception, RetentionException) else RetentionException.from_mapping(exception)
        item.validate(now=now)
        validated.append(item)
    return validated


def group_active_exceptions_by_owner(
    exceptions: Iterable[RetentionException | Mapping[str, object]],
    *,
    now: datetime | None = None,
) -> Dict[str, List[RetentionException]]:
    grouped: Dict[str, List[RetentionException]] = defaultdict(list)
    for exception in validate_retention_exceptions(exceptions, now=now):
        grouped[exception.owner].append(exception)
    return dict(grouped)


def _parse_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValueError("retention exception expiration and review date are required")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _as_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
