"""Shared helpers for Skillchain modules: ids, hashing, and the public-safe key check.

Reuses the rollout/WorkGraph forbidden-key walker so the privacy boundary is defined once.
"""

from __future__ import annotations

import hashlib
import json

from codetrials.workgraph.common import find_forbidden_keys, hash_obj, make_id, public_summary

__all__ = [
    "canonical",
    "find_forbidden_keys",
    "hash_obj",
    "make_id",
    "public_summary",
    "sha",
]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(obj: object) -> str:
    """Canonical JSON string (sorted keys, tight separators) for hashing/signing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
