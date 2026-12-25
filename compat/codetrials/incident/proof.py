"""Tamper-evident incident proof package.

Incident proofs are deliberately public-safe: they bind the incident-forensics
artifacts by hash, record the decision and reason codes, and sign that compact
summary. They do not copy raw telemetry, diffs, prompts, paths, customer data,
or provider payloads into the proof.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import uuid
import zipfile
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import cast

from codetrials import __version__

INCIDENT_PROOF_VERSION = "1.0"
_KEY_ENV = "CODETRIALS_INCIDENT_PROOF_KEY"
_DEFAULT_KEY = "codetrials-local-incident-proof-key"
_SIGNING_CONTEXT = "codetrials-incident-proof-v1"

_HASH_FIELDS: tuple[tuple[str, str], ...] = (
    ("incident_hash", "incident.json"),
    ("linked_release_hash", "linked-release.json"),
    ("timeline_hash", "timeline.json"),
    ("causal_graph_hash", "causal-graph.json"),
    ("attribution_hash", "attribution.json"),
    ("failure_classification_hash", "failure-classification.json"),
    ("impact_hash", "impact.json"),
    ("recovery_plan_hash", "recovery-plan.json"),
    ("recovery_verification_hash", "recovery-verification.json"),
    ("postmortem_hash", "postmortem.md"),
    ("followups_hash", "followups.json"),
    ("policy_update_plan_hash", "policy-update-plan.json"),
)

_REQUIRED_HASH_FIELDS: tuple[str, ...] = ("incident_hash", "linked_release_hash")


class IncidentProofError(ValueError):
    """Raised when an incident proof cannot be built, loaded, or verified."""


@dataclass(frozen=True, slots=True)
class IncidentProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    incident_hash: str
    linked_release_hash: str
    timeline_hash: str
    causal_graph_hash: str
    attribution_hash: str
    failure_classification_hash: str
    impact_hash: str
    recovery_plan_hash: str
    recovery_verification_hash: str
    postmortem_hash: str
    followups_hash: str
    policy_update_plan_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        if not with_signature:
            data.pop("signature", None)
        return data


@dataclass(frozen=True, slots=True)
class IncidentProofVerification:
    valid: bool
    errors: tuple[str, ...]
    checked_hashes: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {
            "valid": self.valid,
            "errors": list(self.errors),
            "checked_hashes": dict(self.checked_hashes),
        }


def build_incident_proof(repo_root: Path, incident_id: str = "latest") -> IncidentProof:
    """Build a signed public proof from managed incident artifacts."""
    paths = _artifact_paths(repo_root, incident_id)
    hashes = {field: _hash_file(paths[field]) for field, _ in _HASH_FIELDS}
    missing_required = [field for field in _REQUIRED_HASH_FIELDS if not hashes[field]]
    if missing_required:
        names = ", ".join(_field_filename(field) for field in missing_required)
        raise IncidentProofError(f"missing required incident proof evidence: {names}")

    payloads = _load_public_payloads(paths)
    incident_ref = _incident_ref(payloads)
    reason_codes = _reason_codes(payloads)
    decision = _decision(payloads)
    proof_id = _proof_id(incident_ref, hashes)
    proof = IncidentProof(
        proof_version=INCIDENT_PROOF_VERSION,
        proof_id=proof_id,
        created_at=_utc_now(),
        codetrials_version=_codetrials_version(),
        decision=decision,
        reason_codes=reason_codes,
        **hashes,
    )
    return replace(proof, signature=_sign(proof))


def verify_incident_proof(
    proof: IncidentProof,
    *,
    repo_root: Path | None = None,
    incident_id: str = "latest",
) -> IncidentProofVerification:
    """Verify a proof signature and, when available, local evidence hashes."""
    errors: list[str] = []
    checked: dict[str, str] = {}
    if proof.proof_version != INCIDENT_PROOF_VERSION:
        errors.append(f"unsupported proof version: {proof.proof_version}")
    if not proof.signature:
        errors.append("signature is missing")
    elif not hmac.compare_digest(_sign(proof), proof.signature):
        errors.append("signature does not match proof payload")

    for field in _REQUIRED_HASH_FIELDS:
        if not getattr(proof, field):
            errors.append(f"{_field_filename(field)} evidence is required")

    if repo_root is not None:
        paths = _artifact_paths(repo_root, incident_id)
        for field, filename in _HASH_FIELDS:
            expected = str(getattr(proof, field))
            if not expected:
                continue
            actual = _hash_file(paths[field])
            checked[field] = actual
            if not actual:
                errors.append(f"{filename} evidence is missing")
            elif actual != expected:
                errors.append(f"{filename} hash mismatch")

    return IncidentProofVerification(
        valid=not errors,
        errors=tuple(errors),
        checked_hashes=checked,
    )


def verify_incident_proof_file(
    repo_root: Path,
    path: Path,
    *,
    incident_id: str = "latest",
) -> IncidentProofVerification:
    return verify_incident_proof(
        load_incident_proof_file(path),
        repo_root=repo_root,
        incident_id=incident_id,
    )


def incident_proof_to_json(proof: IncidentProof) -> str:
    return json.dumps(proof.to_dict(), indent=2, sort_keys=True) + "\n"


def load_incident_proof_file(path: Path) -> IncidentProof:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentProofError(f"incident proof not found: {path}") from error
    except json.JSONDecodeError as error:
        raise IncidentProofError(f"invalid incident proof JSON: {path}: {error}") from error
    if not isinstance(raw, dict):
        raise IncidentProofError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], raw)
    missing = [field for field, _ in _HASH_FIELDS if field not in payload]
    required = [
        "proof_version",
        "proof_id",
        "created_at",
        "codetrials_version",
        "decision",
        "reason_codes",
        "signature",
    ]
    missing.extend(field for field in required if field not in payload)
    if missing:
        raise IncidentProofError(f"malformed incident proof: missing {', '.join(missing)}")
    return IncidentProof(
        proof_version=str(payload["proof_version"]),
        proof_id=str(payload["proof_id"]),
        created_at=str(payload["created_at"]),
        codetrials_version=str(payload["codetrials_version"]),
        incident_hash=str(payload["incident_hash"]),
        linked_release_hash=str(payload["linked_release_hash"]),
        timeline_hash=str(payload["timeline_hash"]),
        causal_graph_hash=str(payload["causal_graph_hash"]),
        attribution_hash=str(payload["attribution_hash"]),
        failure_classification_hash=str(payload["failure_classification_hash"]),
        impact_hash=str(payload["impact_hash"]),
        recovery_plan_hash=str(payload["recovery_plan_hash"]),
        recovery_verification_hash=str(payload["recovery_verification_hash"]),
        postmortem_hash=str(payload["postmortem_hash"]),
        followups_hash=str(payload["followups_hash"]),
        policy_update_plan_hash=str(payload["policy_update_plan_hash"]),
        decision=str(payload["decision"]),
        reason_codes=tuple(_strings(payload, "reason_codes")),
        signature=str(payload["signature"]),
    )


def write_incident_proof(proof: IncidentProof, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(incident_proof_to_json(proof), encoding="utf-8")
    return path


def explain_incident_proof(
    proof: IncidentProof,
    verification: IncidentProofVerification | None = None,
) -> str:
    result = verification or verify_incident_proof(proof)
    lines = [
        f"# Incident proof {proof.proof_id}",
        "",
        f"Status: {'verified' if result.valid else 'INVALID'}",
        f"Decision: {proof.decision}",
        f"Created: {proof.created_at}",
        f"CodeTrials version: {proof.codetrials_version}",
        f"Reason codes: {', '.join(proof.reason_codes) or 'none'}",
        "",
        "## Bound artifact hashes",
    ]
    for field, filename in _HASH_FIELDS:
        value = str(getattr(proof, field))
        lines.append(f"- {filename}: {value[:24] if value else 'missing'}")
    if result.errors:
        lines.extend(["", "## Verification errors"])
        lines.extend(f"- {error}" for error in result.errors)
    lines.extend(
        [
            "",
            "_This public proof contains hashes, decisions, and reason codes only; "
            "raw incident evidence stays in managed local artifacts._",
        ]
    )
    return "\n".join(lines) + "\n"


def bundle_incident_proof(repo_root: Path, incident_id: str, out: Path) -> Path:
    """Create a compact ZIP containing the proof plus public managed artifacts."""
    proof = build_incident_proof(repo_root, incident_id)
    paths = _artifact_paths(repo_root, incident_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {
        "proof_id": proof.proof_id,
        "incident_id": incident_id,
        "artifacts": {},
    }
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("incident-proof.json", incident_proof_to_json(proof))
        artifact_hashes = cast(dict[str, str], manifest["artifacts"])
        for field, filename in _HASH_FIELDS:
            path = paths[field]
            digest = str(getattr(proof, field))
            if not digest or not path.is_file():
                continue
            archive.write(path, f"artifacts/{filename}")
            artifact_hashes[f"artifacts/{filename}"] = digest
        archive.writestr("manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return out


def _artifact_paths(repo_root: Path, incident_id: str) -> dict[str, Path]:
    base = repo_root / ".codetrials" / "incidents"
    latest = base / "latest"
    if incident_id == "latest":
        return {
            field: latest / filename
            for field, filename in _HASH_FIELDS
        }
    return {
        "incident_hash": base / "incidents" / f"{incident_id}.json",
        "linked_release_hash": base / "incidents" / f"{incident_id}-linked-release.json",
        "timeline_hash": base / "timelines" / f"{incident_id}.json",
        "causal_graph_hash": base / "causal-graphs" / f"{incident_id}.json",
        "attribution_hash": base / "evidence" / f"{incident_id}-attribution.json",
        "failure_classification_hash": (
            base / "evidence" / f"{incident_id}-failure-classification.json"
        ),
        "impact_hash": base / "evidence" / f"{incident_id}-impact.json",
        "recovery_plan_hash": base / "evidence" / f"{incident_id}-recovery-plan.json",
        "recovery_verification_hash": (
            base / "evidence" / f"{incident_id}-recovery-verification.json"
        ),
        "postmortem_hash": base / "evidence" / f"{incident_id}-postmortem.md",
        "followups_hash": base / "evidence" / f"{incident_id}-followups.json",
        "policy_update_plan_hash": base / "evidence" / f"{incident_id}-policy-update-plan.json",
    }


def _load_public_payloads(paths: Mapping[str, Path]) -> dict[str, Mapping[str, object]]:
    payloads: dict[str, Mapping[str, object]] = {}
    for field, path in paths.items():
        if not path.is_file() or path.suffix != ".json":
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(raw, dict):
            payloads[field] = cast(Mapping[str, object], raw)
    return payloads


def _incident_ref(payloads: Mapping[str, Mapping[str, object]]) -> str:
    incident = payloads.get("incident_hash")
    if incident is not None and "incident_id" in incident:
        return str(incident["incident_id"])
    return "latest"


def _decision(payloads: Mapping[str, Mapping[str, object]]) -> str:
    attribution = payloads.get("attribution_hash")
    if not isinstance(attribution, Mapping):
        return "incident_insufficient_evidence"
    classification = str(attribution.get("classification", "insufficient_evidence"))
    if classification == "confirmed_by_fixture":
        return "incident_ai_change_likely"
    if classification in {"likely", "possible"}:
        return "incident_ai_change_likely"
    if classification == "unlikely":
        return "incident_ai_change_unlikely"
    return "incident_insufficient_evidence"


def _reason_codes(payloads: Mapping[str, Mapping[str, object]]) -> tuple[str, ...]:
    codes: list[str] = ["INCIDENT_PROOF_GENERATED"]
    for field in (
        "linked_release_hash",
        "attribution_hash",
        "failure_classification_hash",
        "recovery_plan_hash",
        "recovery_verification_hash",
        "followups_hash",
        "policy_update_plan_hash",
    ):
        payload = payloads.get(field)
        if payload is None:
            continue
        for key in ("reason_codes", "blocking_reasons", "missing_evidence"):
            codes.extend(_strings(payload, key))
        if field == "linked_release_hash":
            candidates = payload.get("candidates", [])
            if isinstance(candidates, list):
                for item in cast(list[object], candidates):
                    if isinstance(item, dict):
                        codes.extend(_strings(cast(Mapping[str, object], item), "evidence_signals"))
                        codes.extend(_strings(cast(Mapping[str, object], item), "missing_evidence"))
        if field == "policy_update_plan_hash":
            updates = payload.get("updates", [])
            if isinstance(updates, list):
                for item in cast(list[object], updates):
                    if isinstance(item, dict):
                        codes.extend(_strings(cast(Mapping[str, object], item), "reason_codes"))
    return tuple(dict.fromkeys(code for code in codes if code))


def _proof_id(incident_ref: str, hashes: Mapping[str, str]) -> str:
    seed = json.dumps({"incident": incident_ref, "hashes": hashes}, sort_keys=True)
    return f"ctincpf_{_sha(seed)[:16]}_{uuid.uuid4().hex[:8]}"


def _hash_file(path: Path) -> str:
    if not path.is_file():
        return ""
    return f"sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sign(proof: IncidentProof) -> str:
    canonical = json.dumps(
        {
            "context": _SIGNING_CONTEXT,
            "payload": proof.to_dict(with_signature=False),
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _codetrials_version() -> str:
    try:
        return metadata.version("codetrials")
    except metadata.PackageNotFoundError:
        return __version__


def _strings(payload: Mapping[str, object], key: str) -> list[str]:
    value = payload.get(key)
    if isinstance(value, list):
        return [str(item) for item in cast(list[object], value)]
    if isinstance(value, str):
        return [value]
    return []


def _field_filename(field: str) -> str:
    return next(filename for candidate, filename in _HASH_FIELDS if candidate == field)
