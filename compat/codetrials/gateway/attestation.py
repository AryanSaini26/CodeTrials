"""Capability attestation (Phase 6).

Verifies what a tool/server/agent claims it can do, binding declared capabilities/permissions to a
signature and (where available) Skillchain package/SBOM/provenance hashes. Verification recomputes
the HMAC signature; a missing signature is handled conservatively and an invalid one blocks or
requires approval. Public-safe: subject hashes, categories, and a verification status.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import cast

from codetrials.gateway.common import hash_obj, make_id, sign_canonical, verify_signature
from codetrials.gateway.tools import GatewayServer, GatewayTool


@dataclass(frozen=True, slots=True)
class Attestation:
    attestation_id: str
    schema_version: str
    subject_type: str  # tool | server | agent
    subject_hash: str
    declared_capabilities: tuple[str, ...]
    declared_permissions: tuple[str, ...]
    signature_hash: str
    skillchain_package_hash: str
    sbom_hash: str
    provenance_hash: str
    verification_status: str  # valid | invalid | missing | unknown
    created_at: str
    signature: str = ""

    def signed_payload(self) -> dict[str, object]:
        return {
            "subject_type": self.subject_type,
            "subject_hash": self.subject_hash,
            "declared_capabilities": list(self.declared_capabilities),
            "declared_permissions": list(self.declared_permissions),
            "skillchain_package_hash": self.skillchain_package_hash,
        }

    def to_dict(self) -> dict[str, object]:
        return {
            "attestation_id": self.attestation_id,
            "schema_version": self.schema_version,
            "subject_type": self.subject_type,
            "subject_hash": self.subject_hash,
            "declared_capabilities": list(self.declared_capabilities),
            "declared_permissions": list(self.declared_permissions),
            "signature_hash": self.signature_hash,
            "skillchain_package_hash": self.skillchain_package_hash,
            "sbom_hash": self.sbom_hash,
            "provenance_hash": self.provenance_hash,
            "verification_status": self.verification_status,
            "created_at": self.created_at,
            "signature": self.signature,
        }


def attest_tool(tool: GatewayTool, *, skillchain_package_hash: str = "") -> Attestation:
    return _attest("tool", tool.tool_id, tool.capability_categories, tool.permission_categories,
                   tool.signature_status, skillchain_package_hash)


def attest_server(server: GatewayServer, *, skillchain_package_hash: str = "") -> Attestation:
    return _attest("server", server.server_id, (server.server_category,), (),
                   server.signature_status, skillchain_package_hash)


def _attest(
    subject_type: str, subject_id: str, capabilities: tuple[str, ...],
    permissions: tuple[str, ...], signature_status: str, skillchain_package_hash: str,
) -> Attestation:
    subject_hash = hash_obj({"subject": subject_id})
    # A "missing" tool signature yields an unsigned, missing-status attestation.
    status = "missing" if signature_status in {"missing", "unknown"} else \
        ("invalid" if signature_status == "invalid" else "valid")
    attestation = Attestation(
        attestation_id=make_id("ctattest", [subject_id, subject_type]),
        schema_version="1.0",
        subject_type=subject_type,
        subject_hash=subject_hash,
        declared_capabilities=capabilities,
        declared_permissions=permissions,
        signature_hash="",
        skillchain_package_hash=skillchain_package_hash,
        sbom_hash="",
        provenance_hash="",
        verification_status=status,
        created_at=datetime.now(UTC).isoformat(),
    )
    if status == "valid":
        signature = sign_canonical(attestation.signed_payload())
        return replace(attestation, signature=signature, signature_hash=hash_obj(signature))
    return attestation


def verify_attestation(attestation: Attestation) -> dict[str, object]:
    reason_codes: list[str] = []
    if attestation.verification_status == "missing":
        reason_codes.append("GATEWAY_TOOL_UNATTESTED")
        return {"verified": False, "status": "missing", "reason_codes": reason_codes}
    if not attestation.signature or not verify_signature(
            attestation.signed_payload(), attestation.signature):
        reason_codes.append("GATEWAY_TOOL_SIGNATURE_INVALID")
        return {"verified": False, "status": "invalid", "reason_codes": reason_codes}
    return {"verified": True, "status": "valid", "reason_codes": ["GATEWAY_TOOL_ATTESTED"]}


def attestation_from_dict(raw: dict[str, object]) -> Attestation:
    def _tup(key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", raw.get(key, [])))

    return Attestation(
        attestation_id=str(raw.get("attestation_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        subject_type=str(raw.get("subject_type", "tool")),
        subject_hash=str(raw.get("subject_hash", "")),
        declared_capabilities=_tup("declared_capabilities"),
        declared_permissions=_tup("declared_permissions"),
        signature_hash=str(raw.get("signature_hash", "")),
        skillchain_package_hash=str(raw.get("skillchain_package_hash", "")),
        sbom_hash=str(raw.get("sbom_hash", "")),
        provenance_hash=str(raw.get("provenance_hash", "")),
        verification_status=str(raw.get("verification_status", "unknown")),
        created_at=str(raw.get("created_at", "")),
        signature=str(raw.get("signature", "")),
    )


def explain_attestation(attestation: Attestation) -> str:
    verdict = verify_attestation(attestation)
    return (
        f"Attestation {attestation.attestation_id} ({attestation.subject_type}): "
        f"status {attestation.verification_status}, verified {verdict['verified']}."
    )
