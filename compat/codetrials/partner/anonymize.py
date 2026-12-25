"""Anonymize a report payload for sharing outside the engagement."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import cast

from codetrials.risk import scan_and_redact

# Keys whose values are stripped entirely (repo names, paths, identities).
_DROP_KEYS: frozenset[str] = frozenset(
    {
        "repo",
        "repo_name",
        "repo_path",
        "repo_root",
        "path",
        "file",
        "file_path",
        "suite_path",
        "artifact_directory",
        "worktree_path",
        "base_commit",
        "user",
        "username",
        "requested_by",
        "author",
        "email",
        "source_ref",
        "logs",
        "log",
    }
)


def anonymize(payload: object) -> object:
    """Recursively drop identifying keys and redact secrets in any value."""
    if isinstance(payload, Mapping):
        result: dict[str, object] = {}
        for key, value in cast("Mapping[object, object]", payload).items():
            key_str = str(key)
            if key_str.lower() in _DROP_KEYS:
                result[key_str] = "[redacted]"
                continue
            result[key_str] = anonymize(value)
        return result
    if isinstance(payload, str):
        return scan_and_redact(payload, "partner.anonymize").text
    if isinstance(payload, Sequence) and not isinstance(payload, str | bytes):
        return [anonymize(item) for item in cast("Sequence[object]", payload)]
    return payload
