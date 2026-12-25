"""Evidence linker (Phase 5).

Links a source-free finding to the source-free evidence artifacts and proofs the existing CodeTrials
subsystems already produce (Control Tower, Exposure, Identity, MCP Trust, Change, Live, ADR, Trust,
Gateway, Sensor, Red Team). It reads their public ``.codetrials/<system>/latest`` proofs and records
linked artifact hashes, proof statuses, and freshness buckets — never raw content. Missing optional
evidence becomes a warning; a missing finding fails.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.reasons import EVIDENCE_SOURCES

SCHEMA_VERSION = "1.0"

# Per-source proof file candidates under ``.codetrials/<system>/latest``.
_PROOF_CANDIDATES: dict[str, tuple[str, tuple[str, ...]]] = {
    "control_tower": ("control-tower", ("control-tower-proof.json",)),
    "exposure": ("exposure", ("exposure-proof.json", "proof.json")),
    "identity": ("identity", ("identity-proof.json", "proof.json")),
    "mcp_trust": ("mcp-trust", ("mcp-trust-proof.json", "proof.json")),
    "change": ("change", ("change-proof.json", "proof.json")),
    "live": ("live", ("live-proof.json", "proof.json")),
    "adr": ("adr", ("adr-proof.json", "proof.json")),
    "trust": ("trust", ("trust-proof.json", "proof.json")),
    "gateway": ("gateway", ("gateway-proof.json", "proof.json")),
    "sensor": ("sensor", ("sensor-proof.json", "proof.json")),
    "redteam": ("redteam", ("redteam-proof.json", "proof.json")),
}


def _proof_status(payload: object) -> str:
    if not isinstance(payload, dict):
        return "unknown"
    data = cast("dict[str, object]", payload)
    status = str(data.get("proof_status", data.get("status", "")))
    if "invalid" in status:
        return "invalid"
    if data.get("proof_signature") or data.get("signature") or "valid" in status:
        return "valid"
    return "unknown"


def _artifact_hash(payload: object) -> str:
    if isinstance(payload, dict):
        data = cast("dict[str, object]", payload)
        for key in ("artifact_hash", "proof_hash", "bundle_hash"):
            value = data.get(key)
            if value:
                return str(value)
        return hash_obj(data)
    return "unknown"


def _read_proof(repo_root: Path, source: str) -> tuple[bool, str, str]:
    area, candidates = _PROOF_CANDIDATES[source]
    latest = repo_root / ".codetrials" / area / "latest"
    for name in candidates:
        path = latest / name
        if path.is_file():
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            return True, _proof_status(payload), _artifact_hash(payload)
    return False, "missing", "unknown"


def link_evidence(
    repo_root: Path, finding: object, *, label: str = "local_demo",
) -> dict[str, object]:
    """Link a finding to available source-free evidence proofs across CodeTrials."""
    links: list[dict[str, object]] = []
    linked = 0
    for source in EVIDENCE_SOURCES:
        present, status, artifact_hash = _read_proof(repo_root, source)
        freshness = "current" if present else "missing"
        if present:
            linked += 1
        links.append({
            "evidence_source": source,
            "present": present,
            "proof_status_bucket": status,
            "freshness_bucket": freshness,
            "artifact_hash": artifact_hash if present else "unknown",
        })
    finding_hash = str(cast("dict[str, object]", finding).get("finding_hash", "unknown")) if (
        isinstance(finding, dict)) else "unknown"
    body: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "finding_hash": finding_hash,
        "linked_count": linked,
        "total_sources": len(EVIDENCE_SOURCES),
        "coverage_bucket": _coverage_bucket(linked, len(EVIDENCE_SOURCES)),
        "links": links,
        "reason_codes": (
            ["ROUTER_EVIDENCE_LINKED"] if linked else ["ROUTER_EVIDENCE_MISSING"]),
        "limitations": [
            "evidence_link_records_proof_status_and_hashes_only_not_raw_content",
            "missing_optional_evidence_is_a_warning_not_a_failure",
        ],
    }
    body["routing_evidence_hash"] = hash_obj(
        {k: v for k, v in body.items() if k != "routing_evidence_hash"})
    return body


def _coverage_bucket(linked: int, total: int) -> str:
    if total == 0 or linked == 0:
        return "none"
    ratio = linked / total
    if ratio >= 0.75:
        return "high"
    if ratio >= 0.4:
        return "medium"
    return "low"


def validate_evidence(evidence: object) -> dict[str, object]:
    """Validate routing evidence: finding hash present, structure, and privacy."""
    errors: list[str] = []
    if not isinstance(evidence, dict):
        return {"valid": False, "errors": ["evidence is not a mapping"],
                "reason_code": "ROUTER_EVIDENCE_MISSING"}
    data = cast("dict[str, object]", evidence)
    if not data.get("finding_hash") or data.get("finding_hash") == "unknown":
        errors.append("missing finding_hash (a finding is required)")
    if "links" not in data:
        errors.append("missing links")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "ROUTER_EVIDENCE_LINKED" if ok else "ROUTER_EVIDENCE_MISSING",
    }


def explain_evidence(evidence: object) -> str:
    if not isinstance(evidence, dict):
        return "Routing evidence: unknown."
    data = cast("dict[str, object]", evidence)
    return (
        f"Routing evidence: linked {data.get('linked_count', 0)}/"
        f"{data.get('total_sources', 0)} sources "
        f"(coverage {data.get('coverage_bucket', 'none')}). "
        "Records proof statuses and artifact hashes only — never raw content."
    )
