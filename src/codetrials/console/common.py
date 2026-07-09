"""Shared helpers for the Unified Console: ids, hashing, HMAC signing, public-safe key check.

Reuses the Gateway helpers so the privacy and signing boundaries are defined exactly once across
every CodeTrials area. The console verifies any area's proof generically with these helpers.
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
