"""Skillchain proof package and HMAC signing utilities (used across Phases 14, 18).

Binds every Skillchain decision artifact into one HMAC-SHA256 signature over canonical JSON.
Verification recomputes the signature; tampering with any bound artifact invalidates it. Uses the
same ``CODETRIALS_AGENTOPS_KEY`` as the AgentOps/WorkGraph proofs. Public-safe: hashes, a decision,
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


class SkillchainProofError(ValueError):
    pass


def key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hash_obj(obj: object) -> str:
    if obj is None:
        return ""
    return sha(json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str))


def sign_canonical(payload: object) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hmac.new(key().encode("utf-8"), canonical.encode("utf-8"),
                    hashlib.sha256).hexdigest()


def verify_signature(payload: object, signature: str) -> bool:
    if not signature:
        return False
    return hmac.compare_digest(sign_canonical(payload), signature)


@dataclass(frozen=True, slots=True)
class SkillchainProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    package_hash: str
    manifest_hash: str
    conformance_hash: str
    permissions_hash: str
    sbom_hash: str
    scan_hash: str
    compatibility_hash: str
    sandbox_hash: str
    provenance_hash: str
    signature_hash: str
    registry_entry_hash: str
    install_plan_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        if not with_signature:
            data.pop("signature", None)
        return data


def build_skillchain_proof(
    *,
    package: dict[str, object] | None = None,
    manifest: dict[str, object] | None = None,
    conformance: dict[str, object] | None = None,
    permissions: dict[str, object] | None = None,
    sbom: dict[str, object] | None = None,
    scan: dict[str, object] | None = None,
    compatibility: dict[str, object] | None = None,
    sandbox: dict[str, object] | None = None,
    provenance: dict[str, object] | None = None,
    signature_record: dict[str, object] | None = None,
    registry_entry: dict[str, object] | None = None,
    install_plan: dict[str, object] | None = None,
    decision: str = "package_verified",
    reason_codes: tuple[str, ...] = (),
) -> SkillchainProof:
    if manifest is None:
        raise SkillchainProofError("proof requires a manifest")
    seed = manifest
    proof = SkillchainProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctscpf_{sha(str(seed))[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        package_hash=hash_obj(package),
        manifest_hash=hash_obj(manifest),
        conformance_hash=hash_obj(conformance),
        permissions_hash=hash_obj(permissions),
        sbom_hash=hash_obj(sbom),
        scan_hash=hash_obj(scan),
        compatibility_hash=hash_obj(compatibility),
        sandbox_hash=hash_obj(sandbox),
        provenance_hash=hash_obj(provenance),
        signature_hash=hash_obj(signature_record),
        registry_entry_hash=hash_obj(registry_entry),
        install_plan_hash=hash_obj(install_plan),
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_skillchain_proof(proof: SkillchainProof) -> bool:
    if not proof.signature:
        return False
    return hmac.compare_digest(
        sign_canonical(proof.to_dict(with_signature=False)), proof.signature)


def skillchain_proof_from_dict(raw: dict[str, object]) -> SkillchainProof:
    return SkillchainProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        package_hash=str(raw.get("package_hash", "")),
        manifest_hash=str(raw.get("manifest_hash", "")),
        conformance_hash=str(raw.get("conformance_hash", "")),
        permissions_hash=str(raw.get("permissions_hash", "")),
        sbom_hash=str(raw.get("sbom_hash", "")),
        scan_hash=str(raw.get("scan_hash", "")),
        compatibility_hash=str(raw.get("compatibility_hash", "")),
        sandbox_hash=str(raw.get("sandbox_hash", "")),
        provenance_hash=str(raw.get("provenance_hash", "")),
        signature_hash=str(raw.get("signature_hash", "")),
        registry_entry_hash=str(raw.get("registry_entry_hash", "")),
        install_plan_hash=str(raw.get("install_plan_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def bundle_proof(proof: SkillchainProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("skillchain-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: SkillchainProof) -> str:
    valid = "valid" if verify_skillchain_proof(proof) else "INVALID"
    return (
        f"Skillchain proof {proof.proof_id} (v{proof.proof_version}): decision {proof.decision}, "
        f"signature {valid}. Reason codes: {', '.join(proof.reason_codes) or 'none'}."
    )
