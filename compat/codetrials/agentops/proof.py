"""AgentOps proof package.

Binds every AgentOps artifact (task, classified task, benchmark, trust model, routing policy,
routing decision, trace features, monitor result, intervention) into one HMAC-SHA256 signature over
canonical JSON. Verification recomputes the signature; tampering with any bound artifact
invalidates it. The key comes from ``CODETRIALS_AGENTOPS_KEY`` (a local default is used if unset).
Public-safe: hashes, decision, reason codes, and a signature only.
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


class ProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class AgentOpsProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    task_hash: str
    classified_task_hash: str
    benchmark_hash: str
    trust_model_hash: str
    routing_policy_hash: str
    routing_decision_hash: str
    trace_features_hash: str
    monitor_result_hash: str
    intervention_hash: str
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


def _sign(proof: AgentOpsProof) -> str:
    canonical = json.dumps(proof.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"),
                    hashlib.sha256).hexdigest()


def build_agentops_proof(
    *,
    task: dict[str, object] | None = None,
    classified_task: dict[str, object] | None = None,
    benchmark: dict[str, object] | None = None,
    trust_model: dict[str, object] | None = None,
    routing_policy: object | None = None,
    routing_decision: dict[str, object] | None = None,
    trace_features: dict[str, object] | None = None,
    monitor_result: dict[str, object] | None = None,
    intervention: dict[str, object] | None = None,
    require_benchmark: bool = False,
    require_trust_model: bool = False,
) -> AgentOpsProof:
    if routing_decision is None and monitor_result is None:
        raise ProofError("proof requires at least a routing decision or a monitor result")
    if require_benchmark and benchmark is None:
        raise ProofError("proof requires benchmark evidence")
    if require_trust_model and trust_model is None:
        raise ProofError("proof requires a trust model")

    if monitor_result is not None:
        decision = str(monitor_result.get("decision", ""))
        reason_codes = tuple(
            str(c) for c in cast("list[object]", monitor_result.get("reason_codes", [])))
    else:
        rd = routing_decision or {}
        decision = str(rd.get("decision", ""))
        reason_codes = tuple(str(c) for c in cast("list[object]", rd.get("reason_codes", [])))

    seed = (routing_decision or monitor_result or {})
    proof = AgentOpsProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctagentopspf_{_sha(str(seed))[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        task_hash=_hash_obj(task),
        classified_task_hash=_hash_obj(classified_task),
        benchmark_hash=_hash_obj(benchmark),
        trust_model_hash=_hash_obj(trust_model),
        routing_policy_hash=_hash_obj(routing_policy),
        routing_decision_hash=_hash_obj(routing_decision),
        trace_features_hash=_hash_obj(trace_features),
        monitor_result_hash=_hash_obj(monitor_result),
        intervention_hash=_hash_obj(intervention),
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(proof, signature=_sign(proof))


def verify_agentops_proof(proof: AgentOpsProof) -> bool:
    if not proof.signature:
        return False
    expected = _sign(proof)
    return hmac.compare_digest(expected, proof.signature)


def proof_from_dict(raw: dict[str, object]) -> AgentOpsProof:
    return AgentOpsProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        task_hash=str(raw.get("task_hash", "")),
        classified_task_hash=str(raw.get("classified_task_hash", "")),
        benchmark_hash=str(raw.get("benchmark_hash", "")),
        trust_model_hash=str(raw.get("trust_model_hash", "")),
        routing_policy_hash=str(raw.get("routing_policy_hash", "")),
        routing_decision_hash=str(raw.get("routing_decision_hash", "")),
        trace_features_hash=str(raw.get("trace_features_hash", "")),
        monitor_result_hash=str(raw.get("monitor_result_hash", "")),
        intervention_hash=str(raw.get("intervention_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def bundle_proof(proof: AgentOpsProof, artifacts: dict[str, object], out_path: Path) -> Path:
    """Write a zip bundle containing the proof and a public-safe manifest of artifact hashes."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "proof_id": proof.proof_id,
        "decision": proof.decision,
        "artifact_hashes": {name: _hash_obj(obj) for name, obj in artifacts.items()},
    }
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("agentops-proof.json", json.dumps(proof.to_dict(), indent=2))
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
    return out_path


def explain_proof(proof: AgentOpsProof) -> str:
    valid = "valid" if verify_agentops_proof(proof) else "INVALID"
    return (
        f"AgentOps proof {proof.proof_id} (v{proof.proof_version}): decision {proof.decision}, "
        f"signature {valid}. Reason codes: {', '.join(proof.reason_codes) or 'none'}. "
        f"Binds task, benchmark, trust model, routing, trace features, monitor, and intervention "
        f"hashes."
    )
