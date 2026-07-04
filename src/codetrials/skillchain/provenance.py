"""Provenance and signing (Phase 14).

Attaches provenance (hashes of the source WorkGraph/playbook/evidence/proof, manifest, SBOM,
conformance, scan, sandbox, author identity hash, timestamp) and an HMAC signature to a package.
Verification recomputes the signature; a tampered package or a missing-provenance requirement fails.
Public-safe: hashes, a status, and a signature only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from codetrials.skillchain.common import hash_obj, sha
from codetrials.skillchain.conformance import check_conformance
from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.proof import sign_canonical, verify_signature
from codetrials.skillchain.sbom import generate_sbom
from codetrials.skillchain.scanner import scan_package


@dataclass(frozen=True, slots=True)
class Provenance:
    provenance_id: str
    package_id: str
    schema_version: str
    source_workgraph_hash: str
    source_playbook_hash: str
    source_evidence_hash: str
    source_proof_hash: str
    manifest_hash: str
    sbom_hash: str
    conformance_hash: str
    scan_hash: str
    sandbox_hash: str
    author_identity_hash: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "provenance_id": self.provenance_id,
            "package_id": self.package_id,
            "schema_version": self.schema_version,
            "source_workgraph_hash": self.source_workgraph_hash,
            "source_playbook_hash": self.source_playbook_hash,
            "source_evidence_hash": self.source_evidence_hash,
            "source_proof_hash": self.source_proof_hash,
            "manifest_hash": self.manifest_hash,
            "sbom_hash": self.sbom_hash,
            "conformance_hash": self.conformance_hash,
            "scan_hash": self.scan_hash,
            "sandbox_hash": self.sandbox_hash,
            "author_identity_hash": self.author_identity_hash,
            "created_at": self.created_at,
        }


def generate_provenance(
    package: LoadedPackage, *, author: str = "local", sandbox: dict[str, object] | None = None,
) -> Provenance:
    manifest_provenance = package.manifest.provenance
    sbom = generate_sbom(package)
    conformance = check_conformance(package)
    scan = scan_package(package)
    return Provenance(
        provenance_id=f"ctprov_{sha(package.manifest.package_id + package.content_hash())[:12]}",
        package_id=package.manifest.package_id,
        schema_version="1.0",
        source_workgraph_hash=str(manifest_provenance.get("source_workgraph_hash", "")),
        source_playbook_hash=str(manifest_provenance.get("source_playbook_id", "")),
        source_evidence_hash=hash_obj(manifest_provenance.get("source_evidence")),
        source_proof_hash=hash_obj(manifest_provenance.get("source_proof")),
        manifest_hash=hash_obj(package.manifest.to_dict()),
        sbom_hash=hash_obj(sbom.to_dict()),
        conformance_hash=hash_obj(conformance.to_dict()),
        scan_hash=hash_obj(scan.to_dict()),
        sandbox_hash=hash_obj(sandbox),
        author_identity_hash=sha(author),
        created_at=datetime.now(UTC).isoformat(),
    )


def provenance_from_dict(raw: dict[str, object]) -> Provenance:
    return Provenance(
        provenance_id=str(raw.get("provenance_id", "")),
        package_id=str(raw.get("package_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        source_workgraph_hash=str(raw.get("source_workgraph_hash", "")),
        source_playbook_hash=str(raw.get("source_playbook_hash", "")),
        source_evidence_hash=str(raw.get("source_evidence_hash", "")),
        source_proof_hash=str(raw.get("source_proof_hash", "")),
        manifest_hash=str(raw.get("manifest_hash", "")),
        sbom_hash=str(raw.get("sbom_hash", "")),
        conformance_hash=str(raw.get("conformance_hash", "")),
        scan_hash=str(raw.get("scan_hash", "")),
        sandbox_hash=str(raw.get("sandbox_hash", "")),
        author_identity_hash=str(raw.get("author_identity_hash", "")),
        created_at=str(raw.get("created_at", "")),
    )


def validate_provenance(provenance: Provenance) -> list[str]:
    errors: list[str] = []
    if not provenance.provenance_id.startswith("ctprov_"):
        errors.append("provenance_id must start with ctprov_")
    if not provenance.manifest_hash:
        errors.append("manifest_hash required")
    return errors


# --- Signing ------------------------------------------------------------------


def _signing_payload(package: LoadedPackage) -> dict[str, object]:
    return {
        "package_id": package.manifest.package_id,
        "manifest_hash": hash_obj(package.manifest.to_dict()),
        "content_hash": package.content_hash(),
        "provenance_hash": hash_obj(package.provenance),
    }


def sign_package(package: LoadedPackage, *, signer: str = "local") -> dict[str, object]:
    payload = _signing_payload(package)
    return {
        "package_id": package.manifest.package_id,
        "schema_version": "1.0",
        "signer_identity_hash": sha(signer),
        "signed_payload": payload,
        "signature": sign_canonical(payload),
        "status": "package_signed",
    }


def verify_package(
    package: LoadedPackage, signature: dict[str, object], *, require_provenance: bool = False,
) -> dict[str, object]:
    reason_codes: list[str] = []
    if require_provenance and package.provenance is None:
        reason_codes.append("SKILLCHAIN_PROVENANCE_MISSING")
    expected = _signing_payload(package)
    recorded_payload = signature.get("signed_payload")
    signature_value = str(signature.get("signature", ""))
    payload_matches = recorded_payload == expected
    signature_valid = verify_signature(expected, signature_value) and payload_matches
    if not signature_valid:
        reason_codes.append("SKILLCHAIN_SIGNATURE_INVALID")
    verified = signature_valid and not (require_provenance and package.provenance is None)
    return {
        "verified": verified,
        "signature_status": "package_verified" if signature_valid else "package_install_blocked",
        "reason_codes": reason_codes,
    }


def explain_provenance(provenance: Provenance) -> str:
    return (
        f"Provenance {provenance.provenance_id} for {provenance.package_id}: binds source, "
        f"manifest, SBOM, conformance, scan, and sandbox hashes."
    )


def signature_from_dict(raw: dict[str, object]) -> dict[str, object]:
    return dict(raw)
