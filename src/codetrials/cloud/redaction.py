"""Guard rails so cloud uploads never carry code, diffs, logs, or secrets."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import cast

from codetrials.risk import scan_and_redact

# Keys that must never appear anywhere in an upload payload.
FORBIDDEN_KEYS: frozenset[str] = frozenset(
    {
        "diff",
        "patch",
        "source",
        "source_code",
        "prompt",
        "logs",
        "log",
        "stdout",
        "stderr",
        "secret",
        "secrets",
        "agent_output",
        "raw",
        "file_contents",
        "content",
    }
)


class CloudRedactionError(ValueError):
    """Raised when an upload payload would leak sensitive data."""


def assert_upload_safe(payload: object, *, path: str = "$") -> None:
    """Recursively reject forbidden keys and scan strings for secrets."""
    if isinstance(payload, Mapping):
        for key, value in cast("Mapping[object, object]", payload).items():
            key_str = str(key)
            if key_str.lower() in FORBIDDEN_KEYS:
                raise CloudRedactionError(f"forbidden key in upload at {path}.{key_str}")
            assert_upload_safe(value, path=f"{path}.{key_str}")
    elif isinstance(payload, str):
        if scan_and_redact(payload, "cloud.upload").matches:
            raise CloudRedactionError(f"possible secret in upload at {path}")
    elif isinstance(payload, Sequence) and not isinstance(payload, str | bytes):
        for index, item in enumerate(cast("Sequence[object]", payload)):
            assert_upload_safe(item, path=f"{path}[{index}]")


def redact_text(text: str) -> str:
    """Return text with any detected secrets redacted."""
    return scan_and_redact(text, "cloud.redact").text
