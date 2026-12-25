"""Reviewer feedback labels that improve local policy and trust scoring.

Reviewers label findings and approvals (true/false positive, accepted risk, etc.).
Labels are stored locally and feed the policy optimizer and local trust scoring.
They can be contributed only as anonymized aggregate counts — never the underlying
finding text, ids, paths, or reviewer identities.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

LABELS: frozenset[str] = frozenset(
    {"true_positive", "false_positive", "accepted_risk", "too_noisy", "missed_risk",
     "useful", "not_useful"}
)
TARGET_TYPES: frozenset[str] = frozenset({"finding", "approval"})


class FeedbackError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class FeedbackEntry:
    target_id: str
    target_type: str
    label: str
    category: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _feedback_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "feedback.json"


def load_feedback(repo_root: Path) -> list[FeedbackEntry]:
    path = _feedback_path(repo_root)
    if not path.is_file():
        return []
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [
        FeedbackEntry(
            target_id=str(item["target_id"]), target_type=str(item["target_type"]),
            label=str(item["label"]), category=str(item.get("category", "unknown")),
            created_at=str(item["created_at"]),
        )
        for item in raw
    ]


def record_label(
    repo_root: Path, target_id: str, label: str, *,
    target_type: str = "finding", category: str = "unknown",
) -> FeedbackEntry:
    if label not in LABELS:
        raise FeedbackError(f"unknown label {label!r}; choose from {sorted(LABELS)}")
    if target_type not in TARGET_TYPES:
        raise FeedbackError(f"unknown target type {target_type!r}")
    entry = FeedbackEntry(
        target_id=target_id, target_type=target_type, label=label, category=category,
        created_at=datetime.now(UTC).isoformat(),
    )
    entries = load_feedback(repo_root)
    entries.append(entry)
    path = _feedback_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([e.to_dict() for e in entries], indent=2) + "\n", encoding="utf-8")
    return entry


def feedback_stats(repo_root: Path) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for entry in load_feedback(repo_root):
        counts[entry.label] += 1
    return dict(counts)


def false_positive_categories(repo_root: Path) -> dict[str, int]:
    """Count false-positive / too-noisy labels per finding category."""
    counts: Counter[str] = Counter()
    for entry in load_feedback(repo_root):
        if entry.label in {"false_positive", "too_noisy"} and entry.category != "unknown":
            counts[entry.category] += 1
    return dict(counts)


def missed_risk_categories(repo_root: Path) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for entry in load_feedback(repo_root):
        if entry.label == "missed_risk" and entry.category != "unknown":
            counts[entry.category] += 1
    return dict(counts)


def export_anonymized(repo_root: Path) -> dict[str, object]:
    """Export only aggregate label counts — no ids, categories text, or identities."""
    label_counts = feedback_stats(repo_root)
    payload: dict[str, object] = {
        "schema": "intelligence/feedback-aggregate/v1",
        "label_counts": label_counts,
        "total": sum(label_counts.values()),
    }
    _assert_safe(payload)
    return payload


def _assert_safe(payload: dict[str, object]) -> None:
    from codetrials.cloud.redaction import CloudRedactionError, assert_upload_safe
    from codetrials.telemetry.redaction import TelemetryError, assert_no_forbidden

    try:
        assert_no_forbidden(payload)
        assert_upload_safe(payload)
    except (TelemetryError, CloudRedactionError) as error:
        raise FeedbackError(f"feedback export is not safe: {error}") from error
