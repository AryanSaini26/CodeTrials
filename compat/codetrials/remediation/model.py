"""Normalized object model for security findings and remediation artifacts.

A ``Finding`` is the stable internal representation of a security issue imported from a
scanner. Its public projection carries only categories, IDs (CWE/CVE), buckets, a path
*hash*, and a redacted summary — never raw source, paths, or scanner messages. A private
reference (local-only) can point to the full original detail.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from typing import cast

SCHEMA_VERSION = "1.0"

SOURCES: tuple[str, ...] = (
    "codeql", "semgrep", "snyk", "npm_audit", "pip_audit", "osv", "dependabot",
    "secret_scan", "custom",
)
CATEGORIES: tuple[str, ...] = (
    "sqli", "xss", "auth", "secret", "dependency", "deserialization", "ssrf",
    "path_traversal", "command_injection", "rce", "ci", "iac", "unknown",
)
SEVERITIES: tuple[str, ...] = ("low", "medium", "high", "critical")
CONFIDENCES: tuple[str, ...] = ("low", "medium", "high")
FILE_CATEGORIES: tuple[str, ...] = (
    "source", "test", "config", "ci", "dependency", "secret", "infra", "unknown",
)
LINE_BUCKETS: tuple[str, ...] = ("unknown", "1-50", "51-200", "201-1000", ">1000")


class FindingModelError(ValueError):
    pass


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def new_finding_id(seed: str) -> str:
    return f"ctfnd_{content_hash(seed)[:12]}"


def line_bucket(line: int | None) -> str:
    if line is None or line <= 0:
        return "unknown"
    if line <= 50:
        return "1-50"
    if line <= 200:
        return "51-200"
    if line <= 1000:
        return "201-1000"
    return ">1000"


@dataclass(frozen=True, slots=True)
class Finding:
    finding_id: str
    source: str
    source_finding_id: str
    category: str
    severity: str
    confidence: str
    file_category: str
    path_hash: str
    line_bucket: str
    public_safe_summary: str
    created_at: str
    schema_version: str = SCHEMA_VERSION
    cwe: str | None = None
    cve: str | None = None
    package: str | None = None
    affected_version: str | None = None
    fixed_version: str | None = None
    raw_private_ref: str | None = None
    metadata: dict[str, str] = field(default_factory=lambda: cast("dict[str, str]", {}))

    def validate(self) -> None:
        if self.source not in SOURCES:
            raise FindingModelError(f"invalid source: {self.source!r}")
        if self.category not in CATEGORIES:
            raise FindingModelError(f"invalid category: {self.category!r}")
        if self.severity not in SEVERITIES:
            raise FindingModelError(f"invalid severity: {self.severity!r}")
        if self.confidence not in CONFIDENCES:
            raise FindingModelError(f"invalid confidence: {self.confidence!r}")
        if self.file_category not in FILE_CATEGORIES:
            raise FindingModelError(f"invalid file category: {self.file_category!r}")
        if self.line_bucket not in LINE_BUCKETS:
            raise FindingModelError(f"invalid line bucket: {self.line_bucket!r}")

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    def to_public_dict(self) -> dict[str, object]:
        """Public-safe projection: no raw paths, source, or private ref."""
        return {
            "finding_id": self.finding_id,
            "schema_version": self.schema_version,
            "source": self.source,
            "category": self.category,
            "severity": self.severity,
            "confidence": self.confidence,
            "cwe": self.cwe,
            "cve": self.cve,
            "package": self.package,
            "affected_version": self.affected_version,
            "fixed_version": self.fixed_version,
            "file_category": self.file_category,
            "path_hash": self.path_hash,
            "line_bucket": self.line_bucket,
            "public_safe_summary": self.public_safe_summary,
            "created_at": self.created_at,
        }


def finding_from_dict(item: dict[str, object]) -> Finding:
    def opt(key: str) -> str | None:
        value = item.get(key)
        return str(value) if value is not None else None

    return Finding(
        finding_id=str(item["finding_id"]),
        source=str(item["source"]),
        source_finding_id=str(item.get("source_finding_id", "")),
        category=str(item["category"]),
        severity=str(item["severity"]),
        confidence=str(item.get("confidence", "medium")),
        file_category=str(item.get("file_category", "unknown")),
        path_hash=str(item.get("path_hash", "")),
        line_bucket=str(item.get("line_bucket", "unknown")),
        public_safe_summary=str(item.get("public_safe_summary", "")),
        created_at=str(item.get("created_at", "")),
        schema_version=str(item.get("schema_version", SCHEMA_VERSION)),
        cwe=opt("cwe"),
        cve=opt("cve"),
        package=opt("package"),
        affected_version=opt("affected_version"),
        fixed_version=opt("fixed_version"),
        raw_private_ref=opt("raw_private_ref"),
        metadata=cast("dict[str, str]", item.get("metadata", {})),
    )
