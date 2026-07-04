"""Install proof (Phase 18).

Generates an independently verifiable HMAC proof for install/uninstall decisions, binding hashes of
the package, registry entry, signature, provenance, SBOM, scan, compatibility, sandbox validation,
install plan, and install manifest. Verification recomputes the signature; tampering fails. Reuses
the shared Skillchain signing utilities. Public-safe: hashes, a decision, reason codes, signature.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from typing import cast

from codetrials import __version__
from codetrials.skillchain.proof import (
    hash_obj,
    sha,
    sign_canonical,
    verify_signature,
)

PROOF_VERSION = "1.0"


@dataclass(frozen=True, slots=True)
class InstallProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    package_hash: str
    registry_entry_hash: str
    signature_hash: str
    provenance_hash: str
    sbom_hash: str
    scan_hash: str
    compatibility_hash: str
    sandbox_hash: str
    install_plan_hash: str
    install_manifest_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        if not with_signature:
            data.pop("signature", None)
        return data


def build_install_proof(
    *,
    package: dict[str, object] | None = None,
    registry_entry: dict[str, object] | None = None,
    signature: dict[str, object] | None = None,
    provenance: dict[str, object] | None = None,
    sbom: dict[str, object] | None = None,
    scan: dict[str, object] | None = None,
    compatibility: dict[str, object] | None = None,
    sandbox: dict[str, object] | None = None,
    install_plan: dict[str, object] | None = None,
    install_manifest: dict[str, object] | None = None,
    decision: str = "package_installed",
    reason_codes: tuple[str, ...] = (),
) -> InstallProof:
    proof = InstallProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctinpf_{sha(str(install_plan or package or {}))[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        package_hash=hash_obj(package),
        registry_entry_hash=hash_obj(registry_entry),
        signature_hash=hash_obj(signature),
        provenance_hash=hash_obj(provenance),
        sbom_hash=hash_obj(sbom),
        scan_hash=hash_obj(scan),
        compatibility_hash=hash_obj(compatibility),
        sandbox_hash=hash_obj(sandbox),
        install_plan_hash=hash_obj(install_plan),
        install_manifest_hash=hash_obj(install_manifest),
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_install_proof(proof: InstallProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def install_proof_from_dict(raw: dict[str, object]) -> InstallProof:
    return InstallProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=str(raw.get("proof_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        package_hash=str(raw.get("package_hash", "")),
        registry_entry_hash=str(raw.get("registry_entry_hash", "")),
        signature_hash=str(raw.get("signature_hash", "")),
        provenance_hash=str(raw.get("provenance_hash", "")),
        sbom_hash=str(raw.get("sbom_hash", "")),
        scan_hash=str(raw.get("scan_hash", "")),
        compatibility_hash=str(raw.get("compatibility_hash", "")),
        sandbox_hash=str(raw.get("sandbox_hash", "")),
        install_plan_hash=str(raw.get("install_plan_hash", "")),
        install_manifest_hash=str(raw.get("install_manifest_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def explain_install_proof(proof: InstallProof) -> str:
    valid = "valid" if verify_install_proof(proof) else "INVALID"
    return (
        f"Install proof {proof.proof_id}: decision {proof.decision}, signature {valid}. "
        f"Binds package, registry, signature, provenance, SBOM, scan, compatibility, sandbox, "
        f"plan, and manifest hashes."
    )
