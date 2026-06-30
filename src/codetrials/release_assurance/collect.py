"""Release evidence collector.

Collects references to all pre-merge evidence (ACV, AI-SBOM, policy/context/kernel/remediation/
validation proofs, PR firewall + validation gate, tests, scans, CODEOWNERS approvals, agent
attestation/passport, risk graph, AppSec twin, release history) into one public-safe evidence
context. Missing evidence is recorded explicitly, never silently ignored. Each evidence item is
reduced to presence, a category/decision bucket, and a stable hash — never raw content.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

# The evidence kinds an AI-generated release is expected to reference.
EVIDENCE_KINDS: tuple[str, ...] = (
    "acv_package",
    "ai_sbom",
    "policy_proof",
    "context_proof",
    "kernel_proof",
    "remediation_proof",
    "validation_proof",
    "pr_firewall_result",
    "validation_pr_gate_result",
    "test_results",
    "security_scan_summary",
    "codeowners_approvals",
    "agent_attestation",
    "agent_passport",
    "risk_graph",
    "appsec_twin_manifest",
    "release_history",
)

# Forbidden keys that must never appear in a collected evidence item (public-safe invariant).
_FORBIDDEN_KEYS: frozenset[str] = frozenset({
    "source", "diff", "raw_diff", "logs", "raw_logs", "prompt", "slack", "jira", "linear",
    "pr_body", "issue_body", "path", "file_path", "repo", "repo_name", "company", "username",
    "email", "secret", "token", "session_token", "production_url", "customer", "payment_data",
    "database_rows", "incident_notes", "terminal_output", "tool_response",
})


class CollectError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class EvidenceItem:
    kind: str
    present: bool
    verified: bool | None
    bucket: str
    hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind, "present": self.present, "verified": self.verified,
            "bucket": self.bucket, "hash": self.hash,
        }


@dataclass(frozen=True, slots=True)
class EvidenceContext:
    schema_version: str
    evidence_context_id: str
    created_at: str
    items: tuple[EvidenceItem, ...]
    missing: tuple[str, ...]
    context_hash: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "evidence_context_id": self.evidence_context_id,
            "created_at": self.created_at,
            "items": [i.to_dict() for i in self.items],
            "missing": list(self.missing),
            "context_hash": self.context_hash,
        }


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _bucket_for(kind: str, raw: dict[str, object]) -> str:
    if "approved" in raw:
        return "approved" if bool(raw["approved"]) else "not_approved"
    if "decision" in raw:
        return str(raw["decision"])
    for key in ("trust_bucket", "coverage_bucket", "findings_bucket",
                "owner_category", "prior_releases_bucket"):
        if key in raw:
            return str(raw[key])
    if raw.get("verified") is True:
        return "verified"
    if raw.get("present"):
        return "present"
    return "absent"


def _item(kind: str, raw: object) -> EvidenceItem:
    record = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    present = bool(record.get("present", False))
    verified = record.get("verified")
    verified_val = bool(verified) if isinstance(verified, bool) else None
    existing = record.get("hash")
    digest = str(existing) if isinstance(existing, str) and existing else _sha(
        f"{kind}:{json.dumps(record, sort_keys=True)}")
    return EvidenceItem(kind, present, verified_val, _bucket_for(kind, record), digest)


def collect_from_payload(payload: dict[str, object]) -> EvidenceContext:
    evidence = payload.get("evidence")
    if not isinstance(evidence, dict):
        raise CollectError("payload has no 'evidence' object")
    evidence_map = cast("dict[str, object]", evidence)
    items: list[EvidenceItem] = []
    missing: list[str] = []
    for kind in EVIDENCE_KINDS:
        raw = evidence_map.get(kind)
        item = _item(kind, raw)
        items.append(item)
        if not item.present:
            missing.append(kind)
    digest = _sha("|".join(f"{i.kind}:{i.present}:{i.hash}" for i in items))
    return EvidenceContext(
        schema_version="1.0",
        evidence_context_id=f"ctevd_{digest[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        items=tuple(items),
        missing=tuple(missing),
        context_hash=digest,
    )


def collect_from_fixture(path: Path) -> EvidenceContext:
    if not path.is_file():
        raise CollectError(f"no such fixture: {path}")
    payload = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return collect_from_payload(payload)


def find_forbidden_keys(context: EvidenceContext) -> list[str]:
    """Return any forbidden keys that leaked into the public evidence context (should be empty)."""
    found: list[str] = []
    blob = json.dumps(context.to_dict())
    parsed = cast("dict[str, object]", json.loads(blob))
    _walk_keys(parsed, found)
    return found


def _walk_keys(obj: object, found: list[str]) -> None:
    if isinstance(obj, dict):
        for key, value in cast("dict[str, object]", obj).items():
            if key in _FORBIDDEN_KEYS:
                found.append(key)
            _walk_keys(value, found)
    elif isinstance(obj, list):
        for value in cast("list[object]", obj):
            _walk_keys(value, found)


def pr_header(payload: dict[str, object]) -> dict[str, object]:
    pr = payload.get("pr")
    if not isinstance(pr, dict):
        raise CollectError("payload has no 'pr' object")
    raw = cast("dict[str, object]", pr)
    # Public-safe subset: never echo title/body/paths verbatim into stored artifacts.
    return {
        "source": str(raw.get("source", "local_fixture")),
        "change_type": str(raw.get("change_type", "unknown")),
        "agent_category": str(raw.get("agent_category", "unknown")),
        "base_sha": str(raw.get("base_sha", "")),
        "head_sha": str(raw.get("head_sha", "")),
        "files_changed": raw.get("files_changed", 0),
        "lines_changed": raw.get("lines_changed", 0),
        "routes_touched": raw.get("routes_touched", []),
        "sensitive_domains": raw.get("sensitive_domains", []),
        "dependencies_changed": raw.get("dependencies_changed", []),
        "database_migration_changed": bool(raw.get("database_migration_changed", False)),
        "ci_changed": bool(raw.get("ci_changed", False)),
        "iac_changed": bool(raw.get("iac_changed", False)),
        "feature_flag": raw.get("feature_flag"),
        "rollback_available": bool(raw.get("rollback_available", False)),
    }
