"""Enterprise proof package (v2.3).

Binds every enterprise artifact — config, integrations, inventory, policy, evaluation, audit log,
gateway proofs, and pilot report — into one HMAC-SHA256 signature over canonical JSON. Verification
recomputes the signature; tampering with any bound artifact invalidates it. Reuses the same
``CODETRIALS_AGENTOPS_KEY`` and signing helpers as the Gateway/AgentOps proofs. Public-safe: hashes,
a decision, reason codes, and a signature only — never source, logs, or private data.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.enterprise.common import hash_obj, sha, sign_canonical, verify_signature

PROOF_VERSION = "1.0"

# The artifacts required for a complete enterprise proof.
REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "enterprise-config.yaml",
    "enterprise-inventory.json",
    "enterprise-policy.yaml",
    "evaluation.json",
    "audit-log.jsonl",
)


class EnterpriseProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class EnterpriseProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    config_hash: str
    integrations_hash: str
    inventory_hash: str
    policy_hash: str
    evaluation_hash: str
    audit_log_hash: str
    audit_head_hash: str
    gateway_proof_hash: str
    pilot_report_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        if not with_signature:
            data.pop("signature", None)
        return data


def _hash_text(value: object) -> str:
    """Hash a stored artifact whether it is a JSON object or raw text (yaml/jsonl)."""
    if value is None:
        return hash_obj(None)
    if isinstance(value, str):
        return sha(value)
    return hash_obj(value)


def _audit_head(audit_log: object) -> str:
    if not isinstance(audit_log, str):
        return ""
    from codetrials.enterprise.audit_log import head_hash, parse_jsonl

    return head_hash(parse_jsonl(audit_log))


def build_proof(artifacts: dict[str, object]) -> EnterpriseProof:
    """Build a signed enterprise proof from stored artifacts (missing -> empty hashes)."""
    decision = "enterprise_ready"
    reasons: tuple[str, ...] = ()
    evaluation = artifacts.get("evaluation.json")
    if isinstance(evaluation, dict):
        eval_dict = cast("dict[str, object]", evaluation)
        decision = str(eval_dict.get("worst_decision", decision))
        reasons = tuple(str(r) for r in cast("list[object]", eval_dict.get("reason_codes", [])))

    seed = _hash_text(artifacts.get("evaluation.json")) + _hash_text(
        artifacts.get("enterprise-inventory.json"))
    proof = EnterpriseProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctentpf_{sha(seed)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        config_hash=_hash_text(artifacts.get("enterprise-config.yaml")),
        integrations_hash=_hash_text(artifacts.get("integrations.json")),
        inventory_hash=_hash_text(artifacts.get("enterprise-inventory.json")),
        policy_hash=_hash_text(artifacts.get("enterprise-policy.yaml")),
        evaluation_hash=_hash_text(artifacts.get("evaluation.json")),
        audit_log_hash=_hash_text(artifacts.get("audit-log.jsonl")),
        audit_head_hash=_audit_head(artifacts.get("audit-log.jsonl")),
        gateway_proof_hash=_hash_text(artifacts.get("gateway-proof.json")),
        pilot_report_hash=_hash_text(artifacts.get("pilot-report.json")),
        decision=decision,
        reason_codes=reasons,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_proof(proof: EnterpriseProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def proof_from_dict(raw: dict[str, object]) -> EnterpriseProof:
    return EnterpriseProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        config_hash=str(raw.get("config_hash", "")),
        integrations_hash=str(raw.get("integrations_hash", "")),
        inventory_hash=str(raw.get("inventory_hash", "")),
        policy_hash=str(raw.get("policy_hash", "")),
        evaluation_hash=str(raw.get("evaluation_hash", "")),
        audit_log_hash=str(raw.get("audit_log_hash", "")),
        audit_head_hash=str(raw.get("audit_head_hash", "")),
        gateway_proof_hash=str(raw.get("gateway_proof_hash", "")),
        pilot_report_hash=str(raw.get("pilot_report_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [name for name in REQUIRED_ARTIFACTS if artifacts.get(name) is None]


def bundle_proof(proof: EnterpriseProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("enterprise-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: EnterpriseProof) -> str:
    valid = "valid" if verify_proof(proof) else "INVALID"
    return (
        f"Enterprise proof {proof.proof_id} (v{proof.proof_version}): decision {proof.decision}, "
        f"signature {valid}. Reason codes: {', '.join(proof.reason_codes) or 'none'}. "
        "Binds config, inventory, policy, evaluation, and audit-log head over one signature."
    )
