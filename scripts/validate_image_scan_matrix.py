#!/usr/bin/env python3
"""Validate that every built image is covered by the scan matrix."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Iterable, Set


def _load_names(raw: str) -> Set[str]:
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc

    if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
        raise ValueError("expected a JSON array of image names")

    names = {item.strip() for item in parsed if item.strip()}
    if len(names) != len(parsed):
        raise ValueError("image names must be non-empty strings")
    return names


def validate_scan_coverage(build_images: Iterable[str], scan_images: Iterable[str]) -> None:
    build_set = set(build_images)
    scan_set = set(scan_images)

    missing = sorted(build_set - scan_set)
    extra = sorted(scan_set - build_set)
    if missing or extra:
        details = []
        if missing:
            details.append(f"missing scan targets: {', '.join(missing)}")
        if extra:
            details.append(f"unsupported scan targets: {', '.join(extra)}")
        raise ValueError("; ".join(details))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-images", required=True, help="JSON array from the build matrix")
    parser.add_argument("--scan-images", required=True, help="JSON array from the scan matrix")
    args = parser.parse_args()

    try:
        validate_scan_coverage(_load_names(args.build_images), _load_names(args.scan_images))
    except ValueError as exc:
        print(f"image scan matrix validation failed: {exc}", file=sys.stderr)
        return 1

    print("image scan matrix validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
