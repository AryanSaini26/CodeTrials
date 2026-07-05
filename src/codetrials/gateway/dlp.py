"""Request/response redaction and DLP labels (Phase 12).

Labels sensitive data without exposing raw values. Given a fixture payload, it assigns a data label
per field by inspecting key names and value shapes (never emitting the raw value), and produces a
redacted projection. Public-safe: labels, field-key hashes, and counts only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import cast

from codetrials.gateway.common import sha
from codetrials.gateway.reasons import DATA_LABELS

# (label, key pattern, value pattern)
_RULES: tuple[tuple[str, re.Pattern[str], re.Pattern[str] | None], ...] = (
    ("credential_like", re.compile(r"(?i)password|passwd|private[_-]?key|access[_-]?key"),
     re.compile(r"-----BEGIN|AKIA[0-9A-Z]{16}")),
    ("secret_like", re.compile(r"(?i)secret|api[_-]?key|token|bearer"),
     re.compile(r"(?i)(sk-|xox|ghp_|AKIA)[A-Za-z0-9/+_-]{8,}")),
    ("auth_sensitive", re.compile(r"(?i)auth|oauth|session|jwt|rbac"), None),
    ("payment_sensitive", re.compile(r"(?i)card|payment|iban|cvv|stripe"), None),
    ("customer_sensitive", re.compile(r"(?i)customer|email|phone|ssn|address"),
     re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")),
    ("production_sensitive", re.compile(r"(?i)prod|production|deploy|release"), None),
    ("incident_sensitive", re.compile(r"(?i)incident|postmortem|outage"), None),
    ("source_sensitive", re.compile(r"(?i)source|diff|patch|snippet"), None),
)


@dataclass(frozen=True, slots=True)
class FieldLabel:
    key_hash: str
    label: str

    def to_dict(self) -> dict[str, object]:
        return {"key_hash": self.key_hash, "label": self.label}


@dataclass(frozen=True, slots=True)
class DlpResult:
    payload_hash: str
    field_labels: tuple[FieldLabel, ...]
    label_counts: dict[str, int]
    highest_label: str

    def to_dict(self) -> dict[str, object]:
        return {
            "payload_hash": self.payload_hash,
            "field_labels": [f.to_dict() for f in self.field_labels],
            "label_counts": dict(self.label_counts),
            "highest_label": self.highest_label,
        }


_SEVERITY = {label: i for i, label in enumerate(DATA_LABELS)}


def _label_field(key: str, value: str) -> str:
    for label, key_pattern, value_pattern in _RULES:
        if key_pattern.search(key):
            return label
        if value_pattern is not None and value_pattern.search(value):
            return label
    if key or value:
        return "repo_internal"
    return "unknown_sensitive"


def label_payload(payload: dict[str, object]) -> DlpResult:
    from codetrials.gateway.common import hash_obj

    fields = cast("list[object]", payload.get("fields", []))
    labels: list[FieldLabel] = []
    counts: dict[str, int] = {}
    for field in fields:
        if not isinstance(field, dict):
            continue
        entry = cast("dict[str, object]", field)
        key = str(entry.get("key", ""))
        value = str(entry.get("value_sample", entry.get("value", "")))
        label = _label_field(key, value)
        labels.append(FieldLabel(key_hash=sha(key), label=label))
        counts[label] = counts.get(label, 0) + 1
    highest = "public"
    for label in counts:
        if _SEVERITY.get(label, 0) > _SEVERITY.get(highest, 0):
            highest = label
    return DlpResult(
        payload_hash=hash_obj({"fields": len(labels)}),
        field_labels=tuple(labels), label_counts=counts, highest_label=highest)


def redact_payload(payload: dict[str, object]) -> dict[str, object]:
    """Return a public-safe projection with values replaced by labels (never raw values)."""
    result = label_payload(payload)
    return {
        "redacted": True,
        "field_labels": [f.to_dict() for f in result.field_labels],
        "note": "Raw values are never emitted; each field is represented by a label and key hash.",
    }


def dlp_from_dict(raw: dict[str, object]) -> DlpResult:
    labels_raw = cast("list[object]", raw.get("field_labels", []))
    labels = tuple(
        FieldLabel(key_hash=str(cast("dict[str, object]", f).get("key_hash", "")),
                   label=str(cast("dict[str, object]", f).get("label", "unknown_sensitive")))
        for f in labels_raw if isinstance(f, dict))
    counts_raw = raw.get("label_counts", {})
    counts = (
        {str(k): int(cast("int", v))
         for k, v in cast("dict[str, object]", counts_raw).items()}
        if isinstance(counts_raw, dict) else {})
    return DlpResult(
        payload_hash=str(raw.get("payload_hash", "")),
        field_labels=labels, label_counts=counts,
        highest_label=str(raw.get("highest_label", "public")))


def explain_dlp(result: DlpResult) -> str:
    return (
        f"DLP: {len(result.field_labels)} fields labeled; highest {result.highest_label}; "
        f"counts {result.label_counts}."
    )
