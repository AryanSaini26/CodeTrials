"""External verifier for CodeTrials standard artifacts.

These checks are intentionally offline and lightweight. They do not require a
repository database; they validate portable files such as Agent Change Records,
evidence archives, AI-SBOMs, and signed attestations.
"""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from codetrials.standard.agent_change import validate_standard_file

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class StandardVerifierResult:
    artifact_type: str
    ok: bool
    summary: str
    details: tuple[str, ...] = ()


def verify_standard_record(path: Path) -> StandardVerifierResult:
    result = validate_standard_file(path)
    if result.valid:
        return StandardVerifierResult(
            artifact_type=result.artifact_name,
            ok=True,
            summary="schema and semantic checks passed",
        )
    return StandardVerifierResult(
        artifact_type=result.artifact_name,
        ok=False,
        summary="standard record is invalid",
        details=result.errors,
    )


def verify_standard_attestation(path: Path) -> StandardVerifierResult:
    from codetrials.control_plane import load_attestation, verify_attestation

    try:
        attestation = load_attestation(path)
    except Exception as error:
        return StandardVerifierResult(
            artifact_type="agent_attestation",
            ok=False,
            summary="attestation is malformed",
            details=(str(error),),
        )
    if verify_attestation(attestation):
        return StandardVerifierResult(
            artifact_type="agent_attestation",
            ok=True,
            summary=f"valid signature for {attestation.agent_name}",
            details=(f"runtime_session_id={attestation.runtime_session_id}",),
        )
    return StandardVerifierResult(
        artifact_type="agent_attestation",
        ok=False,
        summary="attestation signature is invalid",
    )


def verify_standard_ai_sbom(path: Path) -> StandardVerifierResult:
    try:
        payload = _json_file(path)
    except Exception as error:
        return StandardVerifierResult(
            artifact_type="ai_sbom",
            ok=False,
            summary="AI-SBOM is malformed",
            details=(str(error),),
        )
    errors: list[str] = []
    session_id = payload.get("runtime_session_id")
    if not isinstance(session_id, str) or not session_id:
        errors.append("missing runtime_session_id")
    manifest_hash = payload.get("evidence_manifest_sha256")
    if not isinstance(manifest_hash, str) or not _SHA256_RE.match(manifest_hash):
        errors.append("missing or invalid evidence_manifest_sha256")
    agent = payload.get("agent")
    if isinstance(agent, dict):
        agent_name = cast("dict[str, object]", agent).get("name")
    else:
        agent_name = payload.get("agent_name")
    if not isinstance(agent_name, str) or not agent_name:
        errors.append("missing agent name")
    if errors:
        return StandardVerifierResult(
            artifact_type="ai_sbom",
            ok=False,
            summary="AI-SBOM verification failed",
            details=tuple(errors),
        )
    return StandardVerifierResult(
        artifact_type="ai_sbom",
        ok=True,
        summary=f"AI-SBOM references runtime session {session_id}",
        details=(f"evidence_manifest_sha256={manifest_hash}",),
    )


def verify_standard_evidence(path: Path) -> StandardVerifierResult:
    if not path.is_file():
        return StandardVerifierResult(
            artifact_type="signed_evidence_bundle",
            ok=False,
            summary="evidence archive does not exist",
        )
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            missing = tuple(
                name
                for name in ("manifest.json", "manifest.sha256", "provenance.json")
                if name not in names
            )
            if missing:
                return StandardVerifierResult(
                    artifact_type="signed_evidence_bundle",
                    ok=False,
                    summary="evidence archive is incomplete",
                    details=tuple(f"missing {name}" for name in missing),
                )
            manifest = archive.read("manifest.json")
            _ = json.loads(manifest.decode("utf-8"))
            expected = archive.read("manifest.sha256").decode("utf-8").split()[0]
            actual = hashlib.sha256(manifest).hexdigest()
            if not _SHA256_RE.match(expected) or actual != expected:
                return StandardVerifierResult(
                    artifact_type="signed_evidence_bundle",
                    ok=False,
                    summary="manifest hash mismatch",
                    details=(f"expected={expected}", f"actual={actual}",),
                )
            return StandardVerifierResult(
                artifact_type="signed_evidence_bundle",
                ok=True,
                summary="manifest hash and required files verified",
            )
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        return StandardVerifierResult(
            artifact_type="signed_evidence_bundle",
            ok=False,
            summary="evidence archive is malformed",
            details=(str(error),),
        )


def _json_file(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("JSON payload must be an object")
    return cast("dict[str, Any]", raw)
