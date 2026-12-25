"""Existing-evidence adapters (Trials 017-020).

Each adapter reads an existing CodeTrials subsystem's public ``.codetrials/<area>/latest`` artifacts
and returns a source-free evidence summary only: artifact category, artifact hash, proof state,
freshness bucket, risk bucket, confidence bucket, reason codes, and aggregate counts. Adapters never
read raw content, never re-run detection, and never let one failing adapter corrupt a run.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.contracts.common import hash_obj
from codetrials.contracts.reasons import EVIDENCE_ADAPTERS


@dataclass(frozen=True, slots=True)
class EvidenceSummary:
    adapter: str
    present: bool
    artifact_hash: str
    proof_status_bucket: str
    freshness_bucket: str
    risk_bucket: str
    confidence_bucket: str
    counts: dict[str, str]
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "adapter": self.adapter,
            "present": self.present,
            "artifact_hash": self.artifact_hash,
            "proof_status_bucket": self.proof_status_bucket,
            "freshness_bucket": self.freshness_bucket,
            "risk_bucket": self.risk_bucket,
            "confidence_bucket": self.confidence_bucket,
            "counts": self.counts,
            "reason_codes": list(self.reason_codes),
        }


# Per-adapter: the .codetrials area and the artifact/proof file candidates.
_ADAPTER_AREA: dict[str, tuple[str, tuple[str, ...]]] = {
    "assessment": ("assessment", ("assessment-run.json", "assessment-findings.json")),
    "control_tower": ("control-tower", ("control-tower-proof.json", "posture-snapshot.json")),
    "identity": ("identity", ("identity-proof.json", "identity-policy-decision.json")),
    "mcp_trust": ("mcp-trust", ("mcp-trust-proof.json", "mcp-policy-decision.json")),
    "exposure": ("exposure", ("exposure-proof.json", "exposure-scorecard.json")),
    "change": ("change", ("change-proof.json", "change-policy-decision.json")),
    "live": ("live", ("live-proof.json", "live-status.json")),
    "gateway": ("gateway", ("gateway-proof.json", "gateway-decision.json")),
    "adr": ("adr", ("adr-proof.json", "adr-detection.json")),
    "trust": ("trust", ("trust-proof.json", "trust-gaps.json")),
    "evidence_router": ("evidence-router", ("evidence-router-bundle.json", "export-proof.json")),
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


def _risk_bucket(payload: object) -> str:
    if isinstance(payload, dict):
        data = cast("dict[str, object]", payload)
        for key in ("overall_risk_bucket", "risk_bucket", "worst_bucket",
                    "overall_exposure_bucket"):
            value = data.get(key)
            if value:
                return str(value)
    return "unknown"


def collect_one(repo_root: Path, adapter: str) -> EvidenceSummary:
    """Read one adapter's source-free evidence summary. Never raises on missing/invalid data."""
    area, candidates = _ADAPTER_AREA.get(adapter, (adapter, ()))
    latest = repo_root / ".codetrials" / area / "latest"
    payload: object = None
    for name in candidates:
        path = latest / name
        if path.is_file():
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                payload = None
            if payload is not None:
                break
    present = payload is not None
    proof_status = _proof_status(payload) if present else "missing"
    freshness = "current" if present else "missing"
    artifact_hash = hash_obj(payload) if present else "unknown"
    reason_codes: tuple[str, ...] = (
        ("CONTRACT_PROOF_INVALID",) if proof_status == "invalid"
        else () if present else ("CONTRACT_EVIDENCE_MISSING",))
    return EvidenceSummary(
        adapter=adapter,
        present=present,
        artifact_hash=artifact_hash,
        proof_status_bucket=proof_status,
        freshness_bucket=freshness,
        risk_bucket=_risk_bucket(payload) if present else "unknown",
        confidence_bucket="high" if present and proof_status == "valid" else (
            "low" if present else "unknown"),
        counts={"artifacts_present": "1" if present else "0"},
        reason_codes=reason_codes,
    )


def collect(repo_root: Path) -> dict[str, EvidenceSummary]:
    """Collect source-free evidence summaries for every adapter."""
    return {adapter: collect_one(repo_root, adapter) for adapter in EVIDENCE_ADAPTERS}


def collect_public(repo_root: Path) -> dict[str, object]:
    return {adapter: summary.to_public_dict() for adapter, summary in collect(repo_root).items()}
