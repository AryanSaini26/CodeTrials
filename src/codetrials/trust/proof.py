"""Trust proof package (Phase 22).

Binds every Trust Center artifact — evidence index, freshness, inventory, control evaluation,
framework map, trust score, gap analysis, questionnaire answers, trust center, audit package, and
OSCAL export — into one HMAC-SHA256 signature over canonical JSON. Verification recomputes the
signature; tampering with any bound artifact invalidates it. Reuses the same signing helpers/key as
every other CodeTrials proof. Public-safe: hashes and a signature only.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from codetrials import __version__
from codetrials.trust.common import hash_obj, sha, sign_canonical, verify_signature

PROOF_VERSION = "1.0"

REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "evidence-index.json", "governance-inventory.json", "control-evaluation.json",
    "trust-score.json")


class TrustProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class TrustProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    evidence_index_hash: str
    evidence_freshness_hash: str
    governance_inventory_hash: str
    control_evaluation_hash: str
    framework_map_hash: str
    trust_score_hash: str
    gap_analysis_hash: str
    questionnaire_answers_hash: str
    trust_center_hash: str
    audit_package_hash: str
    oscal_export_hash: str
    trust_state: str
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


def build_proof(artifacts: dict[str, object]) -> TrustProof:
    """Build a signed trust proof from stored artifacts (missing -> empty hashes)."""
    score = artifacts.get("trust-score.json")
    trust_state = "trust_report_ready"
    if isinstance(score, dict):
        from typing import cast

        trust_state = str(cast("dict[str, object]", score).get("state", trust_state))

    seed = _hash(artifacts.get("control-evaluation.json")) + _hash(
        artifacts.get("trust-score.json"))
    proof = TrustProof(
        proof_version=PROOF_VERSION,
        proof_id=f"cttrustpf_{sha(seed)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        evidence_index_hash=_hash(artifacts.get("evidence-index.json")),
        evidence_freshness_hash=_hash(artifacts.get("evidence-freshness.json")),
        governance_inventory_hash=_hash(artifacts.get("governance-inventory.json")),
        control_evaluation_hash=_hash(artifacts.get("control-evaluation.json")),
        framework_map_hash=_hash(artifacts.get("framework-map.json")),
        trust_score_hash=_hash(artifacts.get("trust-score.json")),
        gap_analysis_hash=_hash(artifacts.get("gap-analysis.json")),
        questionnaire_answers_hash=_hash(artifacts.get("questionnaire-answers.md")),
        trust_center_hash=_hash(artifacts.get("trust-center.html")),
        audit_package_hash=_hash(artifacts.get("audit-package")),
        oscal_export_hash=_hash(artifacts.get("trust-oscal.json")),
        trust_state=trust_state,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_proof(proof: TrustProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def proof_from_dict(raw: dict[str, object]) -> TrustProof:
    def g(key: str) -> str:
        return str(raw.get(key, ""))

    return TrustProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=g("proof_id"),
        created_at=g("created_at"),
        codetrials_version=g("codetrials_version"),
        evidence_index_hash=g("evidence_index_hash"),
        evidence_freshness_hash=g("evidence_freshness_hash"),
        governance_inventory_hash=g("governance_inventory_hash"),
        control_evaluation_hash=g("control_evaluation_hash"),
        framework_map_hash=g("framework_map_hash"),
        trust_score_hash=g("trust_score_hash"),
        gap_analysis_hash=g("gap_analysis_hash"),
        questionnaire_answers_hash=g("questionnaire_answers_hash"),
        trust_center_hash=g("trust_center_hash"),
        audit_package_hash=g("audit_package_hash"),
        oscal_export_hash=g("oscal_export_hash"),
        trust_state=g("trust_state"),
        signature=g("signature"),
    )


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [name for name in REQUIRED_ARTIFACTS if artifacts.get(name) is None]


def bundle_proof(proof: TrustProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("trust-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: TrustProof) -> str:
    valid = "valid" if verify_proof(proof) else "INVALID"
    return (
        f"Trust proof {proof.proof_id} (v{proof.proof_version}): "
        f"state {proof.trust_state}, signature {valid}. "
        "Binds evidence index, freshness, inventory, control evaluation, framework map, trust "
        "score, gaps, questionnaire answers, trust center, audit package, and OSCAL export."
    )
