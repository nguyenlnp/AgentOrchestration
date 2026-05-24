#!/usr/bin/env python3
"""Validate that CI scans every image from the build matrix."""

from __future__ import annotations

import re
import sys
from pathlib import Path


WORKFLOW = Path(".github/workflows/ci.yml")


def _job_block(text: str, job_name: str) -> str:
    match = re.search(rf"^  {re.escape(job_name)}:\n(?P<body>(?:    .+\n|\n)+)", text, re.MULTILINE)
    if not match:
        raise AssertionError(f"missing job: {job_name}")
    return match.group("body")


def _matrix_items(job: str) -> list[str]:
    found = re.findall(r"^          - image: ([a-z0-9._/-]+)\n", job, re.MULTILINE)
    if not found:
        raise AssertionError("image matrix is empty")
    if len(found) != len(set(found)):
        raise AssertionError("image matrix contains duplicates")
    return found


def main() -> int:
    text = WORKFLOW.read_text(encoding="utf-8")
    build = _job_block(text, "build-worker-images")
    scan = _job_block(text, "scan-worker-images")

    build_images = _matrix_items(build)
    scan_images = _matrix_items(scan)
    if build_images != scan_images:
        raise AssertionError(
            "scan matrix must match build matrix: "
            f"build={build_images!r} scan={scan_images!r}"
        )

    if "needs: build-worker-images" not in scan:
        raise AssertionError("scan job must depend on build-worker-images")
    if "scan-results/${{ matrix.image }}.sarif" not in scan:
        raise AssertionError("scan output must be associated with the matrix image")
    if "Unsupported image" not in build or "Unsupported image" not in scan:
        raise AssertionError("jobs must fail on unsupported image names")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"image scan matrix validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
