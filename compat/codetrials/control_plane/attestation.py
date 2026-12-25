"""Signed agent identity attestations.

A PR can *claim* to be authored by an agent; an attestation makes the claim
verifiable. It binds an agent identity to a CodeTrials runtime session and a
commit range, signed with HMAC-SHA256 using a deployment key. Verification
recomputes the signature, so a tampered or spoofed attestation is rejected.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

ATTESTATION_VERSION = "1.0"
_KEY_ENV = "CODETRIALS_ATTESTATION_KEY"


class AttestationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Attestation:
    attestation_version: str
    agent_name: str
    agent_vendor: str | None
    adapter_version: str | None
    runtime_session_id: str
    repo: str
    base_sha: str
    head_sha: str
    created_at: str
    evidence_manifest_sha256: str
    signature: str


def _key() -> str:
    key = os.environ.get(_KEY_ENV)
    if not key:
        # A stable default so local/offline flows work; deployments set the env.
        return "codetrials-local-attestation-key"
    return key


def _signing_input(fields: dict[str, object]) -> str:
    payload = {k: v for k, v in fields.items() if k != "signature"}
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _sign(fields: dict[str, object]) -> str:
    digest = hmac.new(_key().encode("utf-8"), _signing_input(fields).encode("utf-8"),
                      hashlib.sha256)
    return digest.hexdigest()


def evidence_manifest_sha256(actions: list[dict[str, object]]) -> str:
    canonical = json.dumps(actions, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_attestation(
    *,
    agent_name: str,
    runtime_session_id: str,
    repo: str,
    base_sha: str,
    head_sha: str,
    evidence_manifest_sha256: str,
    agent_vendor: str | None = None,
    adapter_version: str | None = None,
) -> Attestation:
    fields: dict[str, object] = {
        "attestation_version": ATTESTATION_VERSION,
        "agent_name": agent_name,
        "agent_vendor": agent_vendor,
        "adapter_version": adapter_version,
        "runtime_session_id": runtime_session_id,
        "repo": repo,
        "base_sha": base_sha,
        "head_sha": head_sha,
        "created_at": datetime.now(UTC).isoformat(),
        "evidence_manifest_sha256": evidence_manifest_sha256,
    }
    signature = _sign(fields)
    return Attestation(signature=signature, **cast("dict[str, str]", fields))


def attestation_to_dict(attestation: Attestation) -> dict[str, object]:
    return {
        "attestation_version": attestation.attestation_version,
        "agent_name": attestation.agent_name,
        "agent_vendor": attestation.agent_vendor,
        "adapter_version": attestation.adapter_version,
        "runtime_session_id": attestation.runtime_session_id,
        "repo": attestation.repo,
        "base_sha": attestation.base_sha,
        "head_sha": attestation.head_sha,
        "created_at": attestation.created_at,
        "evidence_manifest_sha256": attestation.evidence_manifest_sha256,
        "signature": attestation.signature,
    }


def attestation_to_json(attestation: Attestation) -> str:
    return json.dumps(attestation_to_dict(attestation), indent=2) + "\n"


def load_attestation(path: Path) -> Attestation:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    try:
        return Attestation(
            attestation_version=str(raw["attestation_version"]),
            agent_name=str(raw["agent_name"]),
            agent_vendor=cast("str | None", raw.get("agent_vendor")),
            adapter_version=cast("str | None", raw.get("adapter_version")),
            runtime_session_id=str(raw["runtime_session_id"]),
            repo=str(raw["repo"]),
            base_sha=str(raw["base_sha"]),
            head_sha=str(raw["head_sha"]),
            created_at=str(raw["created_at"]),
            evidence_manifest_sha256=str(raw["evidence_manifest_sha256"]),
            signature=str(raw["signature"]),
        )
    except KeyError as error:
        raise AttestationError(f"malformed attestation: missing {error}") from error


def verify_attestation(attestation: Attestation) -> bool:
    expected = _sign(attestation_to_dict(attestation))
    return hmac.compare_digest(expected, attestation.signature)


def attach_pr_comment(attestation: Attestation, pr_ref: str) -> str:
    status = "verified" if verify_attestation(attestation) else "INVALID"
    return (
        f"## CodeTrials agent attestation ({status})\n\n"
        f"- PR: {pr_ref}\n"
        f"- Agent: {attestation.agent_name} ({attestation.agent_vendor or 'unknown vendor'})\n"
        f"- Runtime session: `{attestation.runtime_session_id}`\n"
        f"- Commit range: `{attestation.base_sha[:12]}..{attestation.head_sha[:12]}`\n"
        f"- Evidence manifest: `{attestation.evidence_manifest_sha256[:16]}`\n\n"
        "_Signed by CodeTrials; verify with `codetrials attest verify`._\n"
    )
