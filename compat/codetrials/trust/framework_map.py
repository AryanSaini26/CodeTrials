"""Trust framework mapping engine (Phase 10).

Maps evaluated controls and their evidence to framework objectives. Each objective is
mapped/partial/missing/not_applicable/unknown depending on how many of its required controls are
satisfied. **No compliance or certification claims** — mappings are readiness signals only.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import find_forbidden_keys, hash_obj, make_id
from codetrials.trust.frameworks import (
    MAPPING_DISCLAIMER,
    Objective,
    get_framework,
    normalize_framework_id,
)

SCHEMA_VERSION = "1.0"


def _control_results(evaluation: dict[str, object]) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    for raw in cast("list[object]", evaluation.get("results", []) or []):
        if isinstance(raw, dict):
            result = cast("dict[str, object]", raw)
            out[str(result.get("control_id"))] = result
    return out


def _map_objective(
    objective: Objective, controls: dict[str, dict[str, object]]
) -> dict[str, object]:
    mapped: list[str] = []
    evidence_hashes: list[str] = []
    satisfied = 0
    for control_id in objective.required_controls:
        result = controls.get(control_id)
        if result is None:
            continue
        status = str(result.get("status"))
        if status in ("satisfied", "stale"):
            mapped.append(control_id)
            if status == "satisfied":
                satisfied += 1
            evidence_hashes.extend(
                str(h) for h in cast("list[object]", result.get("evidence_hashes", []) or []))

    total = len(objective.required_controls)
    limitations: list[str] = []
    if total == 0:
        status = "not_applicable"
    elif satisfied == total:
        status = "mapped"
    elif satisfied > 0 or mapped:
        status = "partial"
        limitations.append("Not all required controls are satisfied with fresh evidence.")
    elif not controls:
        status = "unknown"
    else:
        status = "missing"
        limitations.append("No mapped control evidence for this objective.")

    return {
        "objective_id": objective.objective_id,
        "title": objective.title,
        "mapped_controls": mapped,
        "required_controls": list(objective.required_controls),
        "evidence_hashes": sorted(set(evidence_hashes))[:8],
        "status": status,
        "limitations": limitations,
    }


def map_framework(
    framework_id: str, evaluation: dict[str, object]
) -> dict[str, object]:
    """Map a framework's objectives against a control evaluation."""
    spec = get_framework(framework_id)
    if spec is None:
        raise ValueError(f"unknown framework: {framework_id}")
    controls = _control_results(evaluation)
    objectives = [_map_objective(o, controls) for o in spec.objectives]
    status_counts: dict[str, int] = {}
    for objective in objectives:
        status = str(objective["status"])
        status_counts[status] = status_counts.get(status, 0) + 1
    state = "trust_framework_mapped"
    if status_counts.get("missing") or status_counts.get("partial"):
        state = "trust_framework_gap"
    mapping: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_framework_map",
        "framework_id": normalize_framework_id(framework_id),
        "framework_category": normalize_framework_id(framework_id).replace("-", "_"),
        "state": state,
        "disclaimer": MAPPING_DISCLAIMER,
        "objective_count": len(objectives),
        "status_counts": status_counts,
        "objectives": objectives,
        "reason_codes": ["TRUST_FRAMEWORK_GAP"] if state == "trust_framework_gap" else [],
    }
    mapping["mapping_hash"] = hash_obj(objectives)
    mapping["mapping_id"] = make_id("cttrustmap", mapping["mapping_hash"])
    if find_forbidden_keys(mapping):  # pragma: no cover - defensive
        mapping["objectives"] = []
        mapping["redaction_applied"] = True
    return mapping


def map_custom_policy(
    objective_tuples: list[tuple[str, str, tuple[str, ...]]], evaluation: dict[str, object]
) -> dict[str, object]:
    """Map a custom internal policy (objective_id, title, controls) against a control evaluation."""
    controls = _control_results(evaluation)
    objectives = [
        _map_objective(Objective(oid, title, ctrls), controls)
        for oid, title, ctrls in objective_tuples]
    status_counts: dict[str, int] = {}
    for objective in objectives:
        status = str(objective["status"])
        status_counts[status] = status_counts.get(status, 0) + 1
    state = "trust_framework_mapped"
    if status_counts.get("missing") or status_counts.get("partial"):
        state = "trust_framework_gap"
    mapping: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_framework_map",
        "framework_id": "internal-ai-policy",
        "framework_category": "internal_ai_policy",
        "state": state,
        "disclaimer": MAPPING_DISCLAIMER,
        "objective_count": len(objectives),
        "status_counts": status_counts,
        "objectives": objectives,
        "reason_codes": ["TRUST_FRAMEWORK_GAP"] if state == "trust_framework_gap" else [],
    }
    mapping["mapping_hash"] = hash_obj(objectives)
    mapping["mapping_id"] = make_id("cttrustmap", mapping["mapping_hash"])
    return mapping


def render_mapping_html(mapping: dict[str, object]) -> str:
    import html

    objectives = cast("list[dict[str, object]]", mapping.get("objectives", []) or [])
    rows = "".join(
        f"<tr><td>{html.escape(str(o.get('title')))}</td>"
        f"<td>{html.escape(str(o.get('status')))}</td>"
        f"<td>{len(cast('list[object]', o.get('mapped_controls', []) or []))}/"
        f"{len(cast('list[object]', o.get('required_controls', []) or []))}</td></tr>"
        for o in objectives)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>CodeTrials {html.escape(str(mapping.get('framework_id')))} readiness</title>"
        "</head><body>"
        f"<h1>{html.escape(str(mapping.get('framework_id')))} readiness mapping</h1>"
        f"<p><strong>{html.escape(str(mapping.get('disclaimer')))}</strong></p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Objective</th><th>Status</th><th>Controls mapped</th></tr>"
        f"{rows}</table></body></html>\n")
