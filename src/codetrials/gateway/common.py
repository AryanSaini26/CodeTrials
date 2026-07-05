"""Shared helpers for Gateway modules: ids, hashing, HMAC signing, and the public-safe key check.

Reuses the rollout/WorkGraph forbidden-key walker and the same HMAC key as the AgentOps/Skillchain
proofs so the privacy and signing boundaries are defined once.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os

from codetrials.workgraph.common import find_forbidden_keys, hash_obj, make_id, public_summary

__all__ = [
    "canonical",
    "find_forbidden_keys",
    "hash_obj",
    "make_id",
    "public_summary",
    "sha",
    "sign_canonical",
    "verify_signature",
]

_KEY_ENV = "CODETRIALS_AGENTOPS_KEY"
_DEFAULT_KEY = "codetrials-local-agentops-key"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(obj: object) -> str:
    """Canonical JSON string (sorted keys, tight separators) for hashing/signing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def sign_canonical(payload: object) -> str:
    return hmac.new(_key().encode("utf-8"), canonical(payload).encode("utf-8"),
                    hashlib.sha256).hexdigest()


def verify_signature(payload: object, signature: str) -> bool:
    if not signature:
        return False
    return hmac.compare_digest(sign_canonical(payload), signature)
