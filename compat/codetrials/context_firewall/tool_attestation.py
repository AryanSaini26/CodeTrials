"""Signed tool attestations: make a tool verifiable before an agent trusts it.

An attestation binds a tool's identity, type, schema hash, description hash, and
capabilities to an issuer, signed with HMAC-SHA256. Verification recomputes the
signature, so tampering with the schema, description, or capabilities is detected.
A tool can only become ``verified`` (or ``trusted``) when a valid attestation whose
hashes match the discovered tool is present.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.context_firewall.tools import ToolRecord

_KEY_ENV = "CODETRIALS_CONTEXT_KEY"
_DEFAULT_KEY = "codetrials-local-context-key"
ATTESTATION_VERSION = "1.0"
ISSUERS = ("local-dev", "enterprise-admin", "vendor")


class ToolAttestationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ToolAttestation:
    attestation_version: str
    tool_id: str
    tool_type: str
    schema_hash: str
    description_hash: str
    capabilities: tuple[str, ...]
    created_at: str
    issuer: str
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["capabilities"] = list(self.capabilities)
        if not with_signature:
            data.pop("signature", None)
        return data


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sign(attestation: ToolAttestation) -> str:
    canonical = json.dumps(attestation.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def attestation_hash(attestation: ToolAttestation) -> str:
    canonical = json.dumps(attestation.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_tool_attestation(tool: ToolRecord, *, issuer: str = "local-dev") -> ToolAttestation:
    if issuer not in ISSUERS:
        raise ToolAttestationError(f"unknown issuer {issuer!r}; choose from {ISSUERS}")
    attestation = ToolAttestation(
        attestation_version=ATTESTATION_VERSION, tool_id=tool.tool_id, tool_type=tool.type,
        schema_hash=tool.schema_hash, description_hash=tool.description_hash,
        capabilities=tool.capabilities, created_at=datetime.now(UTC).isoformat(), issuer=issuer,
    )
    return replace(attestation, signature=_sign(attestation))


def verify_tool_attestation(attestation: ToolAttestation) -> bool:
    if not attestation.signature:
        return False
    return hmac.compare_digest(_sign(attestation), attestation.signature)


def attestation_matches_tool(attestation: ToolAttestation, tool: ToolRecord) -> bool:
    """True when the attestation verifies and its hashes match the discovered tool."""
    return (
        verify_tool_attestation(attestation)
        and attestation.tool_id == tool.tool_id
        and attestation.schema_hash == tool.schema_hash
        and attestation.description_hash == tool.description_hash
    )


def apply_attestation(tool: ToolRecord, attestation: ToolAttestation) -> ToolRecord:
    """Upgrade a tool to ``verified`` when a matching valid attestation is present."""
    if not attestation_matches_tool(attestation, tool):
        return tool
    from codetrials.context_firewall.tools import risk_bucket

    return replace(
        tool, trust_status="verified", attestation_hash=attestation_hash(attestation),
        risk_score_bucket=risk_bucket(tool.capabilities, "verified"),
    )


def attestation_to_json(attestation: ToolAttestation) -> str:
    return json.dumps(attestation.to_dict(), indent=2) + "\n"


def _from_dict(raw: dict[str, object]) -> ToolAttestation:
    return ToolAttestation(
        attestation_version=str(raw["attestation_version"]), tool_id=str(raw["tool_id"]),
        tool_type=str(raw["tool_type"]), schema_hash=str(raw["schema_hash"]),
        description_hash=str(raw["description_hash"]),
        capabilities=tuple(cast("list[str]", raw.get("capabilities", []))),
        created_at=str(raw["created_at"]), issuer=str(raw["issuer"]),
        signature=str(raw.get("signature", "")),
    )


def load_tool_attestation(path: Path) -> ToolAttestation:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    try:
        return _from_dict(raw)
    except KeyError as error:
        raise ToolAttestationError(f"malformed attestation: missing {error}") from error


def attestations_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "tools" / "attestations"


def save_tool_attestation(repo_root: Path, attestation: ToolAttestation) -> Path:
    path = attestations_dir(repo_root) / f"{attestation.tool_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(attestation_to_json(attestation), encoding="utf-8")
    return path


def list_tool_attestations(repo_root: Path) -> list[ToolAttestation]:
    directory = attestations_dir(repo_root)
    if not directory.is_dir():
        return []
    return [load_tool_attestation(p) for p in sorted(directory.glob("*.json"))]


def get_tool_attestation(repo_root: Path, tool_id: str) -> ToolAttestation | None:
    path = attestations_dir(repo_root) / f"{tool_id}.json"
    return load_tool_attestation(path) if path.is_file() else None


def attestation_to_dict_safe(
    tool: dict[str, object], *, issuer: str = "local-dev",
) -> dict[str, object]:
    """Create an attestation from a tool dict (SDK helper) and return its dict form."""
    record = ToolRecord(
        tool_id=str(tool["tool_id"]), name=str(tool["name"]), type=str(tool["type"]),
        trust_status=str(tool.get("trust_status", "unverified")),
        capabilities=tuple(cast("list[str]", tool.get("capabilities", []))),
        schema_hash=str(tool["schema_hash"]), description_hash=str(tool["description_hash"]),
        attestation_hash=None, risk_score_bucket=str(tool.get("risk_score_bucket", "low")),
    )
    return create_tool_attestation(record, issuer=issuer).to_dict()


def verify_attestation_dict(attestation: dict[str, object]) -> bool:
    """Verify an attestation from its dict form (SDK helper)."""
    return verify_tool_attestation(_from_dict(attestation))
