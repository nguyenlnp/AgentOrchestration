"""Scheduler container health checks."""

from __future__ import annotations

import os
import socket
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urlparse


@dataclass(frozen=True)
class Dependency:
    name: str
    host: str
    port: int


def _dependency_from_url(name: str, value: str | None) -> Dependency | None:
    if not value:
        return None
    parsed = urlparse(value)
    if not parsed.hostname or not parsed.port:
        raise ValueError(f"{name} must include a host and port")
    return Dependency(name=name, host=parsed.hostname, port=parsed.port)


def configured_dependencies() -> list[Dependency]:
    return [
        dep
        for dep in (
            _dependency_from_url("SCHEDULER_QUEUE_URL", os.getenv("SCHEDULER_QUEUE_URL")),
            _dependency_from_url("SCHEDULER_STORAGE_DSN", os.getenv("SCHEDULER_STORAGE_DSN")),
        )
        if dep is not None
    ]


def check_dependencies(dependencies: Iterable[Dependency], timeout: float = 2.0) -> tuple[bool, list[str]]:
    failures: list[str] = []
    for dep in dependencies:
        try:
            with socket.create_connection((dep.host, dep.port), timeout=timeout):
                pass
        except OSError as exc:
            failures.append(f"{dep.name} unavailable at {dep.host}:{dep.port}: {exc}")
    return not failures, failures


def main() -> int:
    dependencies = configured_dependencies()
    healthy, failures = check_dependencies(dependencies)
    if not healthy:
        for failure in failures:
            print(failure)
        return 1
    print("scheduler dependencies healthy")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
