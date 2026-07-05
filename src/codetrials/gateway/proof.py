"""Gateway proof package (Phase 21).

Binds every gateway decision artifact into one HMAC-SHA256 signature over canonical JSON.
Verification recomputes the signature; tampering with any bound artifact invalidates it. Uses the
same ``CODETRIALS_AGENTOPS_KEY`` as the AgentOps/WorkGraph/Skillchain proofs. Public-safe: hashes, a
decision, reason codes, and a signature only.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.gateway.common import hash_obj, sha, sign_canonical, verify_signature

PROOF_VERSION = "1.0"


class GatewayProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class GatewayProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    agent_identity_hash: str
    tool_identity_hash: str
    attestation_hash: str
    permission_hash: str
    policy_hash: str
    context_hash: str
    credential_plan_hash: str
    credential_lease_hash: str
    call_decision_hash: str
    dataflow_hash: str
    approval_hash: str
    quarantine_hash: str
    kill_event_hash: str
    evidence_bundle_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        if not with_signature:
            data.pop("signature", None)
        return data


def build_gateway_proof(
    *,
    agent: dict[str, object] | None = None,
    tool: dict[str, object] | None = None,
    attestation: dict[str, object] | None = None,
    permission: dict[str, object] | None = None,
    policy: dict[str, object] | None = None,
    context: dict[str, object] | None = None,
    credential_plan: dict[str, object] | None = None,
    credential_lease: dict[str, object] | None = None,
    call_decision: dict[str, object] | None = None,
    dataflow: dict[str, object] | None = None,
    approval: dict[str, object] | None = None,
    quarantine: dict[str, object] | None = None,
    kill_event: dict[str, object] | None = None,
    evidence_bundle: dict[str, object] | None = None,
    decision: str = "gateway_block",
    reason_codes: tuple[str, ...] = (),
) -> GatewayProof:
    if call_decision is None and dataflow is None:
        raise GatewayProofError("proof requires a call decision or a dataflow analysis")
    seed = call_decision or dataflow or {}
    proof = GatewayProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctgwpf_{sha(str(seed))[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        agent_identity_hash=hash_obj(agent),
        tool_identity_hash=hash_obj(tool),
        attestation_hash=hash_obj(attestation),
        permission_hash=hash_obj(permission),
        policy_hash=hash_obj(policy),
        context_hash=hash_obj(context),
        credential_plan_hash=hash_obj(credential_plan),
        credential_lease_hash=hash_obj(credential_lease),
        call_decision_hash=hash_obj(call_decision),
        dataflow_hash=hash_obj(dataflow),
        approval_hash=hash_obj(approval),
        quarantine_hash=hash_obj(quarantine),
        kill_event_hash=hash_obj(kill_event),
        evidence_bundle_hash=hash_obj(evidence_bundle),
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_gateway_proof(proof: GatewayProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def gateway_proof_from_dict(raw: dict[str, object]) -> GatewayProof:
    return GatewayProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        agent_identity_hash=str(raw.get("agent_identity_hash", "")),
        tool_identity_hash=str(raw.get("tool_identity_hash", "")),
        attestation_hash=str(raw.get("attestation_hash", "")),
        permission_hash=str(raw.get("permission_hash", "")),
        policy_hash=str(raw.get("policy_hash", "")),
        context_hash=str(raw.get("context_hash", "")),
        credential_plan_hash=str(raw.get("credential_plan_hash", "")),
        credential_lease_hash=str(raw.get("credential_lease_hash", "")),
        call_decision_hash=str(raw.get("call_decision_hash", "")),
        dataflow_hash=str(raw.get("dataflow_hash", "")),
        approval_hash=str(raw.get("approval_hash", "")),
        quarantine_hash=str(raw.get("quarantine_hash", "")),
        kill_event_hash=str(raw.get("kill_event_hash", "")),
        evidence_bundle_hash=str(raw.get("evidence_bundle_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def bundle_proof(proof: GatewayProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("gateway-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: GatewayProof) -> str:
    valid = "valid" if verify_gateway_proof(proof) else "INVALID"
    return (
        f"Gateway proof {proof.proof_id} (v{proof.proof_version}): decision {proof.decision}, "
        f"signature {valid}. Reason codes: {', '.join(proof.reason_codes) or 'none'}."
    )
