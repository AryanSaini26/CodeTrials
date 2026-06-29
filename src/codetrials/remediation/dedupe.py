"""Finding deduplication and prioritization.

Groups duplicate scanner findings into clusters by a stable signature and builds a
prioritized remediation queue. Prioritization combines severity, confidence, file category,
and category risk into a score bucket. All outputs are public-safe (categories, hashes, and
buckets only).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from codetrials.remediation.model import Finding

_SEVERITY_WEIGHT = {"critical": 40, "high": 30, "medium": 15, "low": 5}
_CONFIDENCE_WEIGHT = {"high": 20, "medium": 10, "low": 3}
_CATEGORY_WEIGHT = {
    "rce": 25, "command_injection": 22, "sqli": 20, "deserialization": 18,
    "ssrf": 16, "auth": 16, "secret": 18, "path_traversal": 14, "xss": 12,
    "dependency": 10, "ci": 8, "iac": 8, "unknown": 4,
}
_FILE_WEIGHT = {
    "ci": 12, "secret": 12, "infra": 10, "auth": 10, "source": 8,
    "config": 6, "dependency": 6, "test": 2, "unknown": 4,
}


def dedupe_signature(finding: Finding) -> str:
    parts = (
        finding.source,
        finding.category,
        finding.cwe or "",
        finding.cve or "",
        finding.package or "",
        finding.affected_version or "",
        finding.path_hash,
        finding.line_bucket,
        finding.source_finding_id,
        finding.public_safe_summary,
    )
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True, slots=True)
class FindingCluster:
    signature: str
    finding_ids: tuple[str, ...]
    representative_id: str
    count: int

    def to_dict(self) -> dict[str, object]:
        return {
            "signature": self.signature,
            "representative_id": self.representative_id,
            "finding_ids": list(self.finding_ids),
            "count": self.count,
        }


def dedupe(findings: list[Finding]) -> list[FindingCluster]:
    groups: dict[str, list[Finding]] = {}
    for finding in findings:
        groups.setdefault(dedupe_signature(finding), []).append(finding)
    clusters: list[FindingCluster] = []
    for signature, members in groups.items():
        ids = tuple(m.finding_id for m in members)
        clusters.append(FindingCluster(signature, ids, ids[0], len(ids)))
    return clusters


def priority_score(finding: Finding) -> int:
    return (
        _SEVERITY_WEIGHT.get(finding.severity, 5)
        + _CONFIDENCE_WEIGHT.get(finding.confidence, 3)
        + _CATEGORY_WEIGHT.get(finding.category, 4)
        + _FILE_WEIGHT.get(finding.file_category, 4)
    )


def priority_bucket(score: int) -> str:
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


@dataclass(frozen=True, slots=True)
class QueueEntry:
    finding_id: str
    category: str
    severity: str
    score: int
    bucket: str

    def to_dict(self) -> dict[str, object]:
        return {
            "finding_id": self.finding_id,
            "category": self.category,
            "severity": self.severity,
            "score": self.score,
            "bucket": self.bucket,
        }


def build_queue(findings: list[Finding]) -> list[QueueEntry]:
    # Deduplicate first: only representatives enter the queue.
    representatives = {c.representative_id for c in dedupe(findings)}
    entries = [
        QueueEntry(
            finding_id=f.finding_id, category=f.category, severity=f.severity,
            score=priority_score(f), bucket=priority_bucket(priority_score(f)),
        )
        for f in findings if f.finding_id in representatives
    ]
    return sorted(entries, key=lambda e: e.score, reverse=True)


def explain_queue_entry(finding: Finding) -> str:
    score = priority_score(finding)
    return (
        f"Finding {finding.finding_id} ({finding.category}, {finding.severity}) scores "
        f"{score} -> {priority_bucket(score)} priority. "
        f"Inputs: severity={_SEVERITY_WEIGHT.get(finding.severity, 5)}, "
        f"confidence={_CONFIDENCE_WEIGHT.get(finding.confidence, 3)}, "
        f"category={_CATEGORY_WEIGHT.get(finding.category, 4)}, "
        f"file={_FILE_WEIGHT.get(finding.file_category, 4)}."
    )
