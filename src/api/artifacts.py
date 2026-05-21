"""Artifact ingestion service helpers."""

import os
from typing import Dict

from fastapi import HTTPException

DEFAULT_MAX_ARTIFACT_BODY_BYTES = 1024 * 1024

_artifact_store: Dict[str, bytes] = {}


def get_max_artifact_body_bytes() -> int:
    raw_value = os.getenv("MAX_ARTIFACT_BODY_BYTES")
    if raw_value is None:
        return DEFAULT_MAX_ARTIFACT_BODY_BYTES

    try:
        limit = int(raw_value)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Invalid artifact body size limit") from exc

    if limit < 1:
        raise HTTPException(status_code=500, detail="Invalid artifact body size limit")
    return limit


def ingest_artifact(artifact_id: str, body: bytes) -> Dict[str, int | str]:
    if not artifact_id.strip():
        raise HTTPException(status_code=400, detail="Artifact id is required")
    if not body:
        raise HTTPException(status_code=400, detail="Artifact body is required")

    max_body_bytes = get_max_artifact_body_bytes()
    if len(body) > max_body_bytes:
        raise HTTPException(status_code=413, detail="Artifact body exceeds maximum size")

    _artifact_store[artifact_id] = body
    return {"artifact_id": artifact_id, "size": len(body), "status": "ingested"}


def get_artifact(artifact_id: str) -> bytes | None:
    return _artifact_store.get(artifact_id)


def clear_artifacts() -> None:
    _artifact_store.clear()
