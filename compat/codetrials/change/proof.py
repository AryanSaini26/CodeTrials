"""Change assurance proof (Phase 10).

Binds every change artifact — change record, scanner evidence, agentic context, conflict risk,
policy decision, evidence bundle, provenance export, and report — into one HMAC-SHA256 signature
over canonical JSON. Verification recomputes the signature; tampering with any bound artifact
invalidates it. Reuses the same signing helpers/key as every other CodeTrials proof. Public-safe:
hashes and a signature only.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from codetrials import __version__
from codetrials.change.common import hash_obj, sha, sign_canonical, verify_signature

PROOF_VERSION = "1.0"

REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "change-record.json", "change-policy-decision.json", "change-evidence-bundle.json")


class ChangeProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ChangeProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    change_record_hash: str
    scanner_evidence_hash: str
    agentic_context_hash: str
    conflict_risk_hash: str
    policy_decision_hash: str
    evidence_bundle_hash: str
    provenance_export_hash: str
    report_hash: str
    recommendation: str
    decision_state: str
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        if not with_signature:
            data.pop("signature", None)
        return data


def _hash(value: object) -> str:
    if value is None:
        return hash_obj(None)
    if isinstance(value, str):
        return sha(value)
    return hash_obj(value)


def build_proof(artifacts: dict[str, object]) -> ChangeProof:
    """Build a signed change assurance proof from stored artifacts (missing -> empty hashes)."""
    policy = artifacts.get("change-policy-decision.json")
    recommendation = "insufficient_evidence"
    decision_state = "change_insufficient_evidence"
    if isinstance(policy, dict):
        from typing import cast

        recommendation = str(cast("dict[str, object]", policy).get(
            "recommendation", recommendation))
        decision_state = str(cast("dict[str, object]", policy).get(
            "decision_state", decision_state))

    seed = _hash(artifacts.get("change-record.json")) + _hash(
        artifacts.get("change-policy-decision.json"))
    proof = ChangeProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctchgpf_{sha(seed)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        change_record_hash=_hash(artifacts.get("change-record.json")),
        scanner_evidence_hash=_hash(artifacts.get("scanner-evidence.json")),
        agentic_context_hash=_hash(artifacts.get("agentic-context.json")),
        conflict_risk_hash=_hash(artifacts.get("coactive-change-risk.json")),
        policy_decision_hash=_hash(artifacts.get("change-policy-decision.json")),
        evidence_bundle_hash=_hash(artifacts.get("change-evidence-bundle.json")),
        provenance_export_hash=_hash(artifacts.get("agentic-change-provenance.json")),
        report_hash=_hash(artifacts.get("change-assurance-report.html")),
        recommendation=recommendation,
        decision_state=decision_state,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_proof(proof: ChangeProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def proof_from_dict(raw: dict[str, object]) -> ChangeProof:
    def g(key: str) -> str:
        return str(raw.get(key, ""))

    return ChangeProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=g("proof_id"),
        created_at=g("created_at"),
        codetrials_version=g("codetrials_version"),
        change_record_hash=g("change_record_hash"),
        scanner_evidence_hash=g("scanner_evidence_hash"),
        agentic_context_hash=g("agentic_context_hash"),
        conflict_risk_hash=g("conflict_risk_hash"),
        policy_decision_hash=g("policy_decision_hash"),
        evidence_bundle_hash=g("evidence_bundle_hash"),
        provenance_export_hash=g("provenance_export_hash"),
        report_hash=g("report_hash"),
        recommendation=g("recommendation"),
        decision_state=g("decision_state"),
        signature=g("signature"),
    )


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [name for name in REQUIRED_ARTIFACTS if artifacts.get(name) is None]


def bundle_proof(proof: ChangeProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("change-assurance-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: ChangeProof) -> str:
    valid = "valid" if verify_proof(proof) else "INVALID"
    return (
        f"Change assurance proof {proof.proof_id} (v{proof.proof_version}): "
        f"recommendation {proof.recommendation}, signature {valid}. "
        "Binds change record, scanner evidence, agentic context, conflict risk, policy decision, "
        "evidence bundle, provenance export, and report."
    )


def load_artifacts(repo_root: Path) -> dict[str, object]:
    """Load the latest change artifacts for proof generation."""
    from codetrials.change.store import load_latest

    names = (
        "change-record.json", "scanner-evidence.json", "agentic-context.json",
        "coactive-change-risk.json", "change-policy-decision.json", "change-evidence-bundle.json",
        "agentic-change-provenance.json", "change-assurance-report.html")
    artifacts: dict[str, object] = {}
    for name in names:
        value = load_latest(repo_root, name)
        if value is not None:
            artifacts[name] = value
    return artifacts
