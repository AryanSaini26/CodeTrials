"""Shared helpers for WorkGraph modules: ids, hashing, and the public-safe key check."""

from __future__ import annotations

import hashlib
import json

# Reuse the rollout forbidden-key walker so the privacy boundary is defined once.
from codetrials.rollout.evidence import find_forbidden_keys

__all__ = ["find_forbidden_keys", "hash_obj", "make_id", "public_summary", "sha"]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hash_obj(obj: object) -> str:
    if obj is None:
        return ""
    return sha(json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str))


def make_id(prefix: str, payload: object) -> str:
    return f"{prefix}_{hash_obj(payload)[:12]}"


def public_summary(text: str, *, limit: int = 140) -> str:
    """Collapse free text into a short, redacted category-style summary.

    Strips anything that looks like a path, URL, email, or code token; keeps only plain words so no
    raw private material survives into a public artifact.
    """
    words: list[str] = []
    for token in text.replace("\n", " ").split():
        lowered = token.lower()
        if any(bad in token for bad in ("/", "\\", "@", "://", ".py", ".ts", ".js", ".sql", "=")):
            continue
        if lowered.startswith(("http", "www")):
            continue
        cleaned = "".join(ch for ch in token if ch.isalnum() or ch in "-_")
        if cleaned:
            words.append(cleaned)
        if len(" ".join(words)) >= limit:
            break
    summary = " ".join(words)[:limit].strip()
    return summary or "requirement"
