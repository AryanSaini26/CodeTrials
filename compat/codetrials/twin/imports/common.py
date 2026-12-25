"""Deterministic source-free import helpers."""

from __future__ import annotations

import hashlib
import json


def artifact_hash(payload: object) -> str:
    return hashlib.sha256(
        json.dumps(payload, separators=(",", ":"), sort_keys=True, default=str).encode()
    ).hexdigest()


def anonymous_category(prefix: str, value: object) -> str:
    return f"{prefix}-{artifact_hash(value)[:16]}"
