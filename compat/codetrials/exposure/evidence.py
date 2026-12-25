"""Source-free exposure evidence bundle (Phase 12).

Assembles the chain of exposure artifacts (graph, paths, blast-radius simulation, choke points,
counterfactual policy result, scorecard, remediation plan) into a single evidence bundle keyed by
artifact hash. Records which required artifacts are present and which are missing so the proof can
attest exactly what evidence backed the exposure result. Source-free: hashes and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "exposure-graph.json",
    "exposure-scorecard.json",
)

OPTIONAL_ARTIFACTS: tuple[str, ...] = (
    "exposure-paths.json",
    "blast-radius-simulation.json",
    "control-chokepoints.json",
    "counterfactual-policy-result.json",
    "exposure-remediation-plan.json",
)


def _artifact_hash(name: str, payload: object) -> str:
    if isinstance(payload, dict):
        existing = cast("dict[str, object]", payload).get("artifact_hash")
        if isinstance(existing, str) and existing:
            return existing
    material: dict[str, object] = {"name": name, "payload": payload}
    return hash_obj(material)


def build_bundle(artifacts: dict[str, object], *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free exposure evidence bundle from a name -> artifact mapping."""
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
            ["EXPOSURE_EVIDENCE_BUNDLE_READY"] if complete
            else ["EXPOSURE_EVIDENCE_BUNDLE_READY", "EXPOSURE_GRAPH_SOURCE_MISSING"]),
        "state": "exposure_medium" if complete else "exposure_insufficient_evidence",
        "reason_code": "EXPOSURE_EVIDENCE_BUNDLE_READY",
    }
    bundle["bundle_id"] = make_id("ctexpbundle", hash_obj(bundle))
    bundle["artifact_hash"] = hash_obj(bundle)
    if find_forbidden_keys(bundle):
        bundle["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return bundle


def validate_bundle(bundle: object) -> dict[str, object]:
    if not isinstance(bundle, dict):
        return {"valid": False, "forbidden": [], "reason_code": "EXPOSURE_EVIDENCE_BUNDLE_READY"}
    data = cast("dict[str, object]", bundle)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("required_artifact_hashes"), dict)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "complete": data.get("evidence_status") == "complete",
        "reason_code": (
            "EXPOSURE_PRIVACY_VIOLATION" if forbidden else "EXPOSURE_EVIDENCE_BUNDLE_READY"),
    }


def explain_bundle(bundle: object) -> str:
    if not isinstance(bundle, dict):
        return "Exposure evidence bundle: unknown."
    data = cast("dict[str, object]", bundle)
    missing = len(cast("list[object]", data.get("missing_required_artifacts", [])))
    return (
        f"Exposure evidence bundle: {data.get('evidence_status', 'unknown')}, "
        f"{data.get('covered_count', 0)} artifact(s) covered, {missing} required missing. "
        "Artifact hashes and reason codes only — no graph internals, source, or private data."
    )
