"""OSCAL-style export (Phase 21).

Exports control results in a **simplified, local** OSCAL-style schema: controls, observations,
findings, evidence references, and responsible-role buckets, with limitations. This is a local
convenience format — it does **not** claim official OSCAL certification or validation against the
upstream OSCAL schema.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"
OSCAL_STYLE_NOTE = (
    "Simplified local OSCAL-style export; not validated against the official OSCAL schema and not "
    "a certification.")


def _status_to_finding(status: str) -> str:
    return {"satisfied": "satisfied", "stale": "satisfied-with-caveat",
            "partial": "not-satisfied", "missing": "not-satisfied",
            "unknown": "not-assessed"}.get(status, "not-assessed")


def export_oscal(
    evaluation: dict[str, object], framework_map: dict[str, object] | None = None
) -> dict[str, object]:
    """Build a simplified OSCAL-style control-results export."""
    results = cast("list[dict[str, object]]", evaluation.get("results", []) or [])
    controls: list[dict[str, object]] = []
    observations: list[dict[str, object]] = []
    findings: list[dict[str, object]] = []
    for result in results:
        control_id = str(result.get("control_id"))
        status = str(result.get("status"))
        evidence_hashes = cast("list[object]", result.get("evidence_hashes", []) or [])
        controls.append({
            "control_id": control_id,
            "responsible_role_bucket": "platform_security",
        })
        observations.append({
            "observation_id": make_id("cttrustobs", {"control": control_id}),
            "control_id": control_id,
            "collected_bucket": "local_evidence",
            "evidence_references": [str(h) for h in evidence_hashes][:8],
        })
        findings.append({
            "finding_id": make_id("cttrustfind", {"control": control_id}),
            "control_id": control_id,
            "finding_status": _status_to_finding(status),
            "limitations": result.get("limitations", []),
        })

    export: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_oscal_style_export",
        "note": OSCAL_STYLE_NOTE,
        "framework_id": (framework_map or {}).get("framework_id", "internal-ai-policy"),
        "control_count": len(controls),
        "controls": controls,
        "observations": observations,
        "findings": findings,
    }
    export["export_hash"] = hash_obj({"controls": controls, "findings": findings})
    export["export_id"] = make_id("cttrustoscal", export["export_hash"])
    return export


def validate_oscal(export: object) -> tuple[bool, list[str]]:
    """Validate against the local OSCAL-style schema (not the official OSCAL schema)."""
    errors: list[str] = []
    if not isinstance(export, dict):
        return False, ["export is not an object"]
    data = cast("dict[str, object]", export)
    if data.get("kind") != "trust_oscal_style_export":
        errors.append("kind must be trust_oscal_style_export")
    for field in ("controls", "observations", "findings"):
        if not isinstance(data.get(field), list):
            errors.append(f"{field} must be a list")
    findings = data.get("findings")
    if isinstance(findings, list):
        valid_statuses = {"satisfied", "satisfied-with-caveat", "not-satisfied", "not-assessed"}
        for raw in cast("list[object]", findings):
            if isinstance(raw, dict):
                status = cast("dict[str, object]", raw).get("finding_status")
                if status not in valid_statuses:
                    errors.append(f"invalid finding_status: {status}")
    return (not errors), errors


def control_results(evaluation: dict[str, object]) -> dict[str, object]:
    """Machine-readable control-results export (a projection of the evaluation)."""
    results = cast("list[dict[str, object]]", evaluation.get("results", []) or [])
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_control_results",
        "count": len(results),
        "results": [
            {"control_id": r.get("control_id"), "status": r.get("status"),
             "coverage_bucket": r.get("coverage_bucket")}
            for r in results
        ],
    }
