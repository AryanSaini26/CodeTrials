"""Source-free identity evidence bundle (Phase 13).

Assembles the chain of identity artifacts (registry, claims, delegation chain, authorization
envelope, scope risk, temporal validity, access review, policy decision) into a single evidence
bundle keyed by artifact hash. It records which required artifacts are present and which are
missing, so the proof can attest exactly what evidence backed the decision. Source-free: hashes and
reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

# Required artifacts (by store filename) that a complete identity evidence bundle should cover.
REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "agent-registry.json",
    "authorization-envelope.json",
    "identity-policy-decision.json",
)

# Optional artifacts that strengthen the bundle when present.
OPTIONAL_ARTIFACTS: tuple[str, ...] = (
    "identity-claims.json",
    "delegation-chain.json",
    "scope-risk.json",
    "temporal-validity.json",
    "access-review.json",
    "revocation-plan.json",
)


def _artifact_hash(name: str, payload: object) -> str:
    if isinstance(payload, dict):
        existing = cast("dict[str, object]", payload).get("artifact_hash")
        if isinstance(existing, str) and existing:
            return existing
    material: dict[str, object] = {"name": name, "payload": payload}
    return hash_obj(material)


def build_bundle(
    artifacts: dict[str, object], *, label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free identity evidence bundle from a name -> artifact mapping."""
    covered: dict[str, str] = {}
    for name, payload in sorted(artifacts.items()):
        if payload is None:
            continue
        covered[name] = _artifact_hash(name, payload)

    missing = [name for name in REQUIRED_ARTIFACTS if name not in covered]
    present_optional = [name for name in OPTIONAL_ARTIFACTS if name in covered]
    complete = not missing
    bundle: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "evidence_status": "complete" if complete else "insufficient",
        "required_artifact_hashes": {
            name: covered[name] for name in REQUIRED_ARTIFACTS if name in covered},
        "optional_artifact_hashes": {name: covered[name] for name in present_optional},
        "missing_required_artifacts": missing,
        "covered_count": len(covered),
        "reason_codes": (
            ["IDENTITY_EVIDENCE_BUNDLE_READY"] if complete
            else ["IDENTITY_EVIDENCE_BUNDLE_READY", "IDENTITY_POLICY_INSUFFICIENT_EVIDENCE"]),
        "state": "identity_warn" if complete else "identity_insufficient_evidence",
        "reason_code": "IDENTITY_EVIDENCE_BUNDLE_READY",
    }
    bundle["bundle_id"] = make_id("ctidbundle", hash_obj(bundle))
    bundle["artifact_hash"] = hash_obj(bundle)
    if find_forbidden_keys(bundle):
        bundle["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return bundle


def validate_bundle(bundle: object) -> dict[str, object]:
    if not isinstance(bundle, dict):
        return {"valid": False, "forbidden": [], "state": "identity_invalid",
                "reason_code": "IDENTITY_EVIDENCE_BUNDLE_READY"}
    data = cast("dict[str, object]", bundle)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("required_artifact_hashes"), dict)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "complete": data.get("evidence_status") == "complete",
        "state": "identity_warn" if ok else "identity_invalid",
        "reason_code": (
            "IDENTITY_PRIVACY_VIOLATION" if forbidden else "IDENTITY_EVIDENCE_BUNDLE_READY"),
    }


def explain_bundle(bundle: object) -> str:
    if not isinstance(bundle, dict):
        return "Identity evidence bundle: unknown."
    data = cast("dict[str, object]", bundle)
    missing = len(cast("list[object]", data.get("missing_required_artifacts", [])))
    return (
        f"Identity evidence bundle: {data.get('evidence_status', 'unknown')}, "
        f"{data.get('covered_count', 0)} artifact(s) covered, "
        f"{missing} required missing. "
        "Artifact hashes and reason codes only — no source, identities, or scopes text."
    )
