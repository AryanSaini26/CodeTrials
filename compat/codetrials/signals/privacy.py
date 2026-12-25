"""Source-free privacy guard for Signal Exchange artifacts.

Reuses the exchange guard (which already rejects raw runtime inputs, secrets, tokens, credentials,
and destination URLs — so protocol endpoint/issuer URLs cannot leak into public artifacts) and adds
a small allowlist reminder. Public signal artifacts carry categories, buckets, hashes, reason codes,
signature status, key ids, and timestamps only.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.exchange.privacy import (
    assert_exchange_public_artifact,
    check_public_artifact_tree,
    contained_output_path,
)

__all__ = [
    "assert_signal_public_artifact",
    "check_signal_artifact_tree",
    "contained_output_path",
]


def assert_signal_public_artifact(payload: object, *, source: str) -> None:
    """Reject any raw runtime input, secret, token, credential, or endpoint URL. Fails closed."""
    assert_exchange_public_artifact(payload, source=source)


def check_signal_artifact_tree(root: Path, *, label: str = "local_demo") -> object:
    """Scan a signals artifact tree for source-free violations."""
    return check_public_artifact_tree(root, label=label)
