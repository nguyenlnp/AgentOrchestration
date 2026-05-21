import socket

import pytest

from src.scheduler_healthcheck import Dependency, check_dependencies, configured_dependencies


def test_configured_dependencies_parse_urls(monkeypatch):
    monkeypatch.setenv("SCHEDULER_QUEUE_URL", "redis://queue.internal:6379/0")
    monkeypatch.setenv("SCHEDULER_STORAGE_DSN", "postgresql://db.internal:5432/app")

    assert configured_dependencies() == [
        Dependency("SCHEDULER_QUEUE_URL", "queue.internal", 6379),
        Dependency("SCHEDULER_STORAGE_DSN", "db.internal", 5432),
    ]


def test_configured_dependencies_reject_urls_without_port(monkeypatch):
    monkeypatch.setenv("SCHEDULER_QUEUE_URL", "redis://queue.internal/0")
    monkeypatch.delenv("SCHEDULER_STORAGE_DSN", raising=False)

    with pytest.raises(ValueError, match="host and port"):
        configured_dependencies()


def test_check_dependencies_reports_failed_connections(monkeypatch):
    def fail_connection(address, timeout):
        raise OSError("connection refused")

    monkeypatch.setattr(socket, "create_connection", fail_connection)

    healthy, failures = check_dependencies([Dependency("queue", "localhost", 6379)])

    assert healthy is False
    assert failures == ["queue unavailable at localhost:6379: connection refused"]


def test_check_dependencies_accepts_successful_connections(monkeypatch):
    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(socket, "create_connection", lambda address, timeout: Connection())

    healthy, failures = check_dependencies([Dependency("queue", "localhost", 6379)])

    assert healthy is True
    assert failures == []
