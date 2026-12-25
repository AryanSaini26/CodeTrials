"""Shared helpers for the Agent Identity Fabric: ids, hashing, HMAC signing, redaction.

Reuses the Gateway helpers so the privacy and signing boundaries are defined exactly once across
every CodeTrials area. The identity authorization proof is verified generically with these helpers,
exactly like every other area's proof.
"""

from __future__ import annotations

from codetrials.gateway.common import (
    canonical,
    find_forbidden_keys,
    hash_obj,
    make_id,
    public_summary,
    sha,
    sign_canonical,
    verify_signature,
)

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
