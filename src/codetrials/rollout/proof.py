"""Rollout proof package.

Binds every rollout artifact (collected evidence, census, adoption, retention, cost, value, risk,
policy compliance, portfolio, simulation, recommendations) into one HMAC-SHA256 signature over
canonical JSON. Verification recomputes the signature; tampering with any bound artifact invalidates
it. Uses the same ``CODETRIALS_AGENTOPS_KEY`` as the AgentOps proof. Public-safe: hashes, decision,
reason codes, and a signature only.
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


class RolloutProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class RolloutProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    collected_evidence_hash: str
    agent_census_hash: str
    adoption_hash: str
    retention_hash: str
    cost_analysis_hash: str
    value_proxy_hash: str
    risk_analysis_hash: str
    policy_compliance_hash: str
    portfolio_recommendation_hash: str
    simulation_hash: str
    recommendation_hash: str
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


def _sign(proof: RolloutProof) -> str:
    canonical = json.dumps(proof.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"),
                    hashlib.sha256).hexdigest()


def build_rollout_proof(
    *,
    collected_evidence: dict[str, object] | None = None,
    agent_census: dict[str, object] | None = None,
    adoption: dict[str, object] | None = None,
    retention: dict[str, object] | None = None,
    cost_analysis: dict[str, object] | None = None,
    value_proxies: dict[str, object] | None = None,
    risk_analysis: dict[str, object] | None = None,
    policy_compliance: dict[str, object] | None = None,
    portfolio: dict[str, object] | None = None,
    simulation: dict[str, object] | None = None,
    recommendations: dict[str, object] | None = None,
    require_evidence: bool = True,
) -> RolloutProof:
    if require_evidence and collected_evidence is None:
        raise RolloutProofError("proof requires collected evidence")
    if recommendations is None and portfolio is None:
        raise RolloutProofError("proof requires a portfolio or recommendation artifact")

    source = recommendations or portfolio or {}
    decision = "needs_more_evidence"
    reason_codes: tuple[str, ...] = ()
    if portfolio is not None:
        recs = cast("list[dict[str, object]]", portfolio.get("recommendations", []))
        if recs:
            decision = str(recs[0].get("decision", "needs_more_evidence"))
            reason_codes = tuple(str(c) for c in cast(
                "list[object]", recs[0].get("reason_codes", [])))

    proof = RolloutProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctrolloutpf_{_sha(str(source))[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        collected_evidence_hash=_hash_obj(collected_evidence),
        agent_census_hash=_hash_obj(agent_census),
        adoption_hash=_hash_obj(adoption),
        retention_hash=_hash_obj(retention),
        cost_analysis_hash=_hash_obj(cost_analysis),
        value_proxy_hash=_hash_obj(value_proxies),
        risk_analysis_hash=_hash_obj(risk_analysis),
        policy_compliance_hash=_hash_obj(policy_compliance),
        portfolio_recommendation_hash=_hash_obj(portfolio),
        simulation_hash=_hash_obj(simulation),
        recommendation_hash=_hash_obj(recommendations),
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(proof, signature=_sign(proof))


def verify_rollout_proof(proof: RolloutProof) -> bool:
    if not proof.signature:
        return False
    return hmac.compare_digest(_sign(proof), proof.signature)


def rollout_proof_from_dict(raw: dict[str, object]) -> RolloutProof:
    return RolloutProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        collected_evidence_hash=str(raw.get("collected_evidence_hash", "")),
        agent_census_hash=str(raw.get("agent_census_hash", "")),
        adoption_hash=str(raw.get("adoption_hash", "")),
        retention_hash=str(raw.get("retention_hash", "")),
        cost_analysis_hash=str(raw.get("cost_analysis_hash", "")),
        value_proxy_hash=str(raw.get("value_proxy_hash", "")),
        risk_analysis_hash=str(raw.get("risk_analysis_hash", "")),
        policy_compliance_hash=str(raw.get("policy_compliance_hash", "")),
        portfolio_recommendation_hash=str(raw.get("portfolio_recommendation_hash", "")),
        simulation_hash=str(raw.get("simulation_hash", "")),
        recommendation_hash=str(raw.get("recommendation_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def bundle_rollout_proof(
    proof: RolloutProof, artifacts: dict[str, object], out_path: Path
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "proof_id": proof.proof_id,
        "decision": proof.decision,
        "artifact_hashes": {name: _hash_obj(obj) for name, obj in artifacts.items()},
    }
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("rollout-proof.json", json.dumps(proof.to_dict(), indent=2))
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
    return out_path


def explain_rollout_proof(proof: RolloutProof) -> str:
    valid = "valid" if verify_rollout_proof(proof) else "INVALID"
    return (
        f"Rollout proof {proof.proof_id} (v{proof.proof_version}): decision {proof.decision}, "
        f"signature {valid}. Reason codes: {', '.join(proof.reason_codes) or 'none'}. "
        f"Binds evidence, census, adoption, retention, cost, value, risk, compliance, portfolio, "
        f"simulation, and recommendation hashes."
    )
