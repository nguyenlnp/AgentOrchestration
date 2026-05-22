#!/usr/bin/env python3
"""Validate Dockerfiles keep network access out of final packaging stages."""

from __future__ import annotations

import re
import sys
from pathlib import Path

FROM_RE = re.compile(r"^\s*FROM\s+\S+(?:\s+AS\s+(?P<name>\S+))?", re.IGNORECASE)
RUN_RE = re.compile(r"^\s*RUN\b", re.IGNORECASE)
NETWORK_NONE_RE = re.compile(r"\s--network=none(?:\s|$)")
FETCH_RE = re.compile(
    r"\b(apt(-get)?|apk|yum|dnf|curl|wget|pip|uv|npm|pnpm|yarn|go|cargo)\b",
    re.IGNORECASE,
)
LOCAL_INSTALL_RE = re.compile(r"(?:\bpip\s+install\b|\bpython\s+-m\s+pip\s+install\b).*(?<!\S)--no-index(?:\s|$)", re.IGNORECASE)


def iter_instructions(path: Path):
    logical = ""
    start = 0
    for lineno, raw in enumerate(path.read_text().splitlines(), 1):
        stripped = raw.rstrip()
        if not logical:
            start = lineno
        logical += stripped[:-1] + " " if stripped.endswith("\\") else stripped
        if stripped.endswith("\\"):
            continue
        yield start, logical.strip()
        logical = ""
    if logical:
        yield start, logical.strip()


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    stage = ""
    final_stage = False
    saw_final = False
    saw_network_off = False

    for lineno, instruction in iter_instructions(path):
        from_match = FROM_RE.match(instruction)
        if from_match:
            stage = (from_match.group("name") or "").lower()
            final_stage = stage in {"final", "runtime", "release", "production"}
            saw_final = saw_final or final_stage
            continue

        if not final_stage or not RUN_RE.match(instruction):
            continue

        if NETWORK_NONE_RE.search(instruction):
            saw_network_off = True

        if FETCH_RE.search(instruction):
            if LOCAL_INSTALL_RE.search(instruction) and NETWORK_NONE_RE.search(instruction):
                continue
            errors.append(
                f"{path}:{lineno}: final stage RUN may fetch from the network; "
                "use local artifacts with --network=none"
            )

    if not saw_final:
        errors.append(f"{path}: missing explicitly named final packaging stage")
    elif not saw_network_off:
        errors.append(f"{path}: final packaging stage has no RUN --network=none validation")
    return errors


def main() -> int:
    paths = [Path(arg) for arg in sys.argv[1:]] or sorted(Path.cwd().glob("Dockerfile*"))
    errors = [error for path in paths for error in validate(path)]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"validated {len(paths)} Dockerfile(s): final packaging is network-off")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
