"""WorkGraph proof package (Phase 23).

Binds every WorkGraph artifact into one HMAC-SHA256 signature over canonical JSON. Verification
recomputes the signature; tampering with any bound artifact invalidates it. Uses the same
``CODETRIALS_AGENTOPS_KEY`` as the AgentOps/rollout proofs. Public-safe: hashes, a decision, reason
codes, and a signature only.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__

_KEY_ENV = "CODETRIALS_AGENTOPS_KEY"
_DEFAULT_KEY = "codetrials-local-agentops-key"
PROOF_VERSION = "1.0"


class WorkGraphProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class WorkGraphProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    requirement_hash: str
    impact_hash: str
    workgraph_hash: str
    simulation_hash: str
    routing_hash: str
    guardrail_plan_hash: str
    approval_plan_hash: str
    execution_plan_hash: str
    node_results_hash: str
    node_verification_hash: str
    integration_verification_hash: str
    release_gate_hash: str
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


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hash_obj(obj: object) -> str:
    if obj is None:
        return ""
    return _sha(json.dumps(obj, sort_keys=True, separators=(",", ":")))


def _sign(proof: WorkGraphProof) -> str:
    canonical = json.dumps(proof.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"),
                    hashlib.sha256).hexdigest()


def build_workgraph_proof(
    *,
    requirement: dict[str, object] | None = None,
    impact: dict[str, object] | None = None,
    workgraph: dict[str, object] | None = None,
    simulation: dict[str, object] | None = None,
    routing: dict[str, object] | None = None,
    guardrail_plan: dict[str, object] | None = None,
    approval_plan: dict[str, object] | None = None,
    execution_plan: dict[str, object] | None = None,
    node_results: dict[str, object] | None = None,
    node_verification: dict[str, object] | None = None,
    integration_verification: dict[str, object] | None = None,
    release_gate: dict[str, object] | None = None,
    evidence_bundle: dict[str, object] | None = None,
    decision: str = "graph_complete",
    reason_codes: tuple[str, ...] = (),
    require_workgraph: bool = True,
) -> WorkGraphProof:
    if require_workgraph and workgraph is None:
        raise WorkGraphProofError("proof requires a workgraph")
    if node_verification is None and node_results is None:
        raise WorkGraphProofError("proof requires node results or verification")

    seed = workgraph or node_verification or {}
    proof = WorkGraphProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctwgpf_{_sha(str(seed))[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        requirement_hash=_hash_obj(requirement),
        impact_hash=_hash_obj(impact),
        workgraph_hash=_hash_obj(workgraph),
        simulation_hash=_hash_obj(simulation),
        routing_hash=_hash_obj(routing),
        guardrail_plan_hash=_hash_obj(guardrail_plan),
        approval_plan_hash=_hash_obj(approval_plan),
        execution_plan_hash=_hash_obj(execution_plan),
        node_results_hash=_hash_obj(node_results),
        node_verification_hash=_hash_obj(node_verification),
        integration_verification_hash=_hash_obj(integration_verification),
        release_gate_hash=_hash_obj(release_gate),
        evidence_bundle_hash=_hash_obj(evidence_bundle),
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(proof, signature=_sign(proof))


def verify_workgraph_proof(proof: WorkGraphProof) -> bool:
    if not proof.signature:
        return False
    return hmac.compare_digest(_sign(proof), proof.signature)


def workgraph_proof_from_dict(raw: dict[str, object]) -> WorkGraphProof:
    return WorkGraphProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        requirement_hash=str(raw.get("requirement_hash", "")),
        impact_hash=str(raw.get("impact_hash", "")),
        workgraph_hash=str(raw.get("workgraph_hash", "")),
        simulation_hash=str(raw.get("simulation_hash", "")),
        routing_hash=str(raw.get("routing_hash", "")),
        guardrail_plan_hash=str(raw.get("guardrail_plan_hash", "")),
        approval_plan_hash=str(raw.get("approval_plan_hash", "")),
        execution_plan_hash=str(raw.get("execution_plan_hash", "")),
        node_results_hash=str(raw.get("node_results_hash", "")),
        node_verification_hash=str(raw.get("node_verification_hash", "")),
        integration_verification_hash=str(raw.get("integration_verification_hash", "")),
        release_gate_hash=str(raw.get("release_gate_hash", "")),
        evidence_bundle_hash=str(raw.get("evidence_bundle_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def bundle_proof(proof: WorkGraphProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("workgraph-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: WorkGraphProof) -> str:
    valid = "valid" if verify_workgraph_proof(proof) else "INVALID"
    return (
        f"WorkGraph proof {proof.proof_id} (v{proof.proof_version}): decision {proof.decision}, "
        f"signature {valid}. Reason codes: {', '.join(proof.reason_codes) or 'none'}. "
        f"Binds requirement, impact, graph, simulation, routing, plans, node results, "
        f"verification, integration, release gate, and evidence hashes."
    )
