"""ADR proof package (Phase 28).

Binds every ADR artifact — telemetry manifest, sessions, detection results, correlation graph,
incidents, risk score, timeline, response plan/result, and evidence bundle — into one HMAC-SHA256
signature over canonical JSON. Verification recomputes the signature; tampering with any bound
artifact invalidates it. Reuses the same signing helpers/key as the Gateway/Enterprise/Red Team
proofs. Public-safe: hashes and a signature only.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from codetrials import __version__
from codetrials.adr.common import hash_obj, sha, sign_canonical, verify_signature

PROOF_VERSION = "1.0"

REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "agent-sessions.json", "detection-results.json", "adr-incidents.json", "adr-evidence.json")


class AdrProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class AdrProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    telemetry_hash: str
    sessions_hash: str
    detections_hash: str
    correlation_hash: str
    incidents_hash: str
    score_hash: str
    timeline_hash: str
    response_plan_hash: str
    response_result_hash: str
    evidence_hash: str
    incident_state: str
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


def build_proof(artifacts: dict[str, object]) -> AdrProof:
    """Build a signed ADR proof from stored artifacts (missing -> empty hashes)."""
    incidents = artifacts.get("adr-incidents.json")
    incident_state = "adr_detection_complete"
    if isinstance(incidents, dict):
        from typing import cast

        if cast("dict[str, object]", incidents).get("incident_count"):
            incident_state = "incident_created"

    seed = _hash(artifacts.get("detection-results.json")) + _hash(
        artifacts.get("adr-incidents.json"))
    proof = AdrProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctadrpf_{sha(seed)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        telemetry_hash=_hash(artifacts.get("telemetry-manifest.json")),
        sessions_hash=_hash(artifacts.get("agent-sessions.json")),
        detections_hash=_hash(artifacts.get("detection-results.json")),
        correlation_hash=_hash(artifacts.get("correlation-graph.json")),
        incidents_hash=_hash(artifacts.get("adr-incidents.json")),
        score_hash=_hash(artifacts.get("risk-score.json")),
        timeline_hash=_hash(artifacts.get("investigation-timeline.json")),
        response_plan_hash=_hash(artifacts.get("response-plan.json")),
        response_result_hash=_hash(artifacts.get("response-result.json")),
        evidence_hash=_hash(artifacts.get("adr-evidence.json")),
        incident_state=incident_state,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_proof(proof: AdrProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def proof_from_dict(raw: dict[str, object]) -> AdrProof:
    return AdrProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        telemetry_hash=str(raw.get("telemetry_hash", "")),
        sessions_hash=str(raw.get("sessions_hash", "")),
        detections_hash=str(raw.get("detections_hash", "")),
        correlation_hash=str(raw.get("correlation_hash", "")),
        incidents_hash=str(raw.get("incidents_hash", "")),
        score_hash=str(raw.get("score_hash", "")),
        timeline_hash=str(raw.get("timeline_hash", "")),
        response_plan_hash=str(raw.get("response_plan_hash", "")),
        response_result_hash=str(raw.get("response_result_hash", "")),
        evidence_hash=str(raw.get("evidence_hash", "")),
        incident_state=str(raw.get("incident_state", "")),
        signature=str(raw.get("signature", "")),
    )


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [name for name in REQUIRED_ARTIFACTS if artifacts.get(name) is None]


def bundle_proof(proof: AdrProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("adr-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: AdrProof) -> str:
    valid = "valid" if verify_proof(proof) else "INVALID"
    return (
        f"ADR proof {proof.proof_id} (v{proof.proof_version}): "
        f"incident state {proof.incident_state}, signature {valid}. "
        "Binds telemetry, sessions, detections, correlation, incidents, score, timeline, "
        "response plan/result, and evidence."
    )
