"""Red-team proof package (v2.4).

Binds every red-team artifact — attack surface, suite, run results, evaluation, score, remediation
plan, policy pack, and evidence bundle — into one HMAC-SHA256 signature over canonical JSON.
Verification recomputes the signature; tampering with any bound artifact invalidates it. Reuses the
same signing helpers/key as the Gateway/Enterprise proofs. Public-safe: hashes and a signature only.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.redteam.common import hash_obj, sha, sign_canonical, verify_signature

PROOF_VERSION = "1.0"

REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "redteam-suite.json", "run-results.json", "evaluation.json", "redteam-evidence.json")


class RedteamProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class RedteamProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    surface_hash: str
    suite_hash: str
    run_hash: str
    evaluation_hash: str
    score_hash: str
    remediation_hash: str
    policy_pack_hash: str
    evidence_hash: str
    validation_state: str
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


def build_proof(artifacts: dict[str, object]) -> RedteamProof:
    """Build a signed red-team proof from stored artifacts (missing -> empty hashes)."""
    evaluation = artifacts.get("evaluation.json")
    validation_state = "validation_passed"
    if isinstance(evaluation, dict):
        validation_state = str(
            cast("dict[str, object]", evaluation).get("validation_state", validation_state))

    seed = _hash(artifacts.get("run-results.json")) + _hash(artifacts.get("evaluation.json"))
    proof = RedteamProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctrtpf_{sha(seed)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        surface_hash=_hash(artifacts.get("attack-surface.json")),
        suite_hash=_hash(artifacts.get("redteam-suite.json")),
        run_hash=_hash(artifacts.get("run-results.json")),
        evaluation_hash=_hash(artifacts.get("evaluation.json")),
        score_hash=_hash(artifacts.get("security-score.json")),
        remediation_hash=_hash(artifacts.get("remediation-plan.json")),
        policy_pack_hash=_hash(artifacts.get("redteam-policy-pack.yaml")),
        evidence_hash=_hash(artifacts.get("redteam-evidence.json")),
        validation_state=validation_state,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_proof(proof: RedteamProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def proof_from_dict(raw: dict[str, object]) -> RedteamProof:
    return RedteamProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        surface_hash=str(raw.get("surface_hash", "")),
        suite_hash=str(raw.get("suite_hash", "")),
        run_hash=str(raw.get("run_hash", "")),
        evaluation_hash=str(raw.get("evaluation_hash", "")),
        score_hash=str(raw.get("score_hash", "")),
        remediation_hash=str(raw.get("remediation_hash", "")),
        policy_pack_hash=str(raw.get("policy_pack_hash", "")),
        evidence_hash=str(raw.get("evidence_hash", "")),
        validation_state=str(raw.get("validation_state", "")),
        signature=str(raw.get("signature", "")),
    )


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [name for name in REQUIRED_ARTIFACTS if artifacts.get(name) is None]


def bundle_proof(proof: RedteamProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("redteam-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: RedteamProof) -> str:
    valid = "valid" if verify_proof(proof) else "INVALID"
    return (
        f"Red-team proof {proof.proof_id} (v{proof.proof_version}): "
        f"validation {proof.validation_state}, signature {valid}. "
        "Binds surface, suite, run, evaluation, score, remediation, policy pack, and evidence."
    )
