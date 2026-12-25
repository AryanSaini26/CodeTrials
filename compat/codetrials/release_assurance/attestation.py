"""Release attestation.

A release attestation binds every release artifact (candidate, evidence context, risk profile,
blast radius, plan, gate result, monitor pack, outcome, rollback plan) into one HMAC-SHA256
signature over canonical JSON. Verification recomputes the signature; tampering with any bound
artifact invalidates it. The key comes from ``CODETRIALS_RELEASE_KEY`` (a local default is used
if unset). Public-safe: hashes, decision, reason codes, and a signature only.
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

from codetrials import __version__

_KEY_ENV = "CODETRIALS_RELEASE_KEY"
_DEFAULT_KEY = "codetrials-local-release-key"
ATTESTATION_VERSION = "1.0"


class AttestationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ReleaseAttestation:
    attestation_version: str
    attestation_id: str
    created_at: str
    codetrials_version: str
    release_candidate_hash: str
    evidence_context_hash: str
    risk_profile_hash: str
    blast_radius_hash: str
    release_plan_hash: str
    gate_result_hash: str
    monitor_pack_hash: str
    outcome_hash: str
    rollback_plan_hash: str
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


def _sign(attestation: ReleaseAttestation) -> str:
    canonical = json.dumps(attestation.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"),
                    hashlib.sha256).hexdigest()


def build_release_attestation(
    *,
    candidate: dict[str, object] | None,
    evidence: dict[str, object] | None,
    risk_profile: dict[str, object] | None,
    blast_radius: dict[str, object] | None,
    plan: dict[str, object] | None,
    gate_result: dict[str, object] | None,
    monitor_pack: dict[str, object] | None,
    outcome: dict[str, object] | None,
    rollback_plan: dict[str, object] | None,
) -> ReleaseAttestation:
    if candidate is None or gate_result is None:
        raise AttestationError("attestation requires at least a candidate and a gate result")
    decision = str(gate_result.get("decision", "release_blocked"))
    reason_codes = tuple(str(c) for c in cast("list[object]",
                                              gate_result.get("reason_codes", [])))
    candidate_id = str(candidate.get("release_candidate_id", ""))
    attestation = ReleaseAttestation(
        attestation_version=ATTESTATION_VERSION,
        attestation_id=f"ctrelatt_{_sha(candidate_id)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        release_candidate_hash=_hash_obj(candidate),
        evidence_context_hash=_hash_obj(evidence),
        risk_profile_hash=_hash_obj(risk_profile),
        blast_radius_hash=_hash_obj(blast_radius),
        release_plan_hash=_hash_obj(plan),
        gate_result_hash=_hash_obj(gate_result),
        monitor_pack_hash=_hash_obj(monitor_pack),
        outcome_hash=_hash_obj(outcome),
        rollback_plan_hash=_hash_obj(rollback_plan),
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(attestation, signature=_sign(attestation))


def verify_release_attestation(attestation: ReleaseAttestation) -> bool:
    return hmac.compare_digest(_sign(attestation), attestation.signature)


def attestation_to_json(attestation: ReleaseAttestation) -> str:
    return json.dumps(attestation.to_dict(), indent=2) + "\n"


def load_release_attestation(path: Path) -> ReleaseAttestation:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return attestation_from_dict(raw)


def attestation_from_dict(raw: dict[str, object]) -> ReleaseAttestation:
    return ReleaseAttestation(
        attestation_version=str(raw.get("attestation_version", ATTESTATION_VERSION)),
        attestation_id=str(raw.get("attestation_id", "")),
        created_at=str(raw.get("created_at", "")),
        codetrials_version=str(raw.get("codetrials_version", "")),
        release_candidate_hash=str(raw.get("release_candidate_hash", "")),
        evidence_context_hash=str(raw.get("evidence_context_hash", "")),
        risk_profile_hash=str(raw.get("risk_profile_hash", "")),
        blast_radius_hash=str(raw.get("blast_radius_hash", "")),
        release_plan_hash=str(raw.get("release_plan_hash", "")),
        gate_result_hash=str(raw.get("gate_result_hash", "")),
        monitor_pack_hash=str(raw.get("monitor_pack_hash", "")),
        outcome_hash=str(raw.get("outcome_hash", "")),
        rollback_plan_hash=str(raw.get("rollback_plan_hash", "")),
        decision=str(raw.get("decision", "")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        signature=str(raw.get("signature", "")),
    )


def explain_attestation(attestation: ReleaseAttestation) -> str:
    return (
        "# Release attestation\n\n"
        f"ID: {attestation.attestation_id}\n"
        f"Decision: {attestation.decision}\n"
        f"Reason codes: {', '.join(attestation.reason_codes) or 'none'}\n"
        f"Bound artifacts: candidate, evidence, risk, blast radius, plan, gate, "
        "monitor pack, outcome, rollback plan.\n"
    )
