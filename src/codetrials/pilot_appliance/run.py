"""Assessment run orchestrator (Phase 11).

Runs the existing CodeTrials v3.x modules in a buyer-friendly assessment sequence (Live GitHub/CI →
Change Assurance → MCP Trust → Identity → Exposure → Control Tower → Evidence Router), collecting
their source-free proof statuses and building an assessment run summary. It reuses existing modules
— it does not re-run detection logic. Missing optional modules become warnings; a blocked scope or
missing required connector stops the run. No live external calls.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj
from codetrials.pilot_appliance.reasons import RUN_MODULES

SCHEMA_VERSION = "1.0"

# Per-run-module: the CodeTrials area whose latest proof indicates it ran.
_MODULE_AREA: dict[str, str] = {
    "live": "live",
    "change": "change",
    "mcp_trust": "mcp-trust",
    "identity": "identity",
    "exposure": "exposure",
    "control_tower": "control-tower",
    "evidence_router": "evidence-router",
}

# Modules that block the run if they are required-but-unavailable. By default all are optional in a
# demo; Control Tower is treated as the anchor module.
_REQUIRED_MODULES: frozenset[str] = frozenset({"control_tower"})


def _module_status(repo_root: Path, module: str) -> tuple[str, str]:
    """Return (run_status_bucket, proof_status_bucket) for a module."""
    area = _MODULE_AREA.get(module, module)
    latest = repo_root / ".codetrials" / area / "latest"
    if not latest.is_dir():
        return "not_run", "missing"
    proofs = sorted(latest.glob("*proof*.json"))
    if not proofs:
        return ("ran", "unknown") if any(latest.glob("*.json")) else ("not_run", "missing")
    try:
        payload = json.loads(proofs[0].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "ran", "unknown"
    return "ran", _proof_status(payload)


def _proof_status(payload: object) -> str:
    if not isinstance(payload, dict):
        return "unknown"
    data = cast("dict[str, object]", payload)
    status = str(data.get("proof_status", data.get("status", "")))
    if "invalid" in status:
        return "invalid"
    if data.get("proof_signature") or data.get("signature") or "valid" in status:
        return "valid"
    return "unknown"


def run_assessment(
    repo_root: Path,
    *,
    scope: object = None,
    connection_plan: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Orchestrate the assessment run over available v3.x module proofs."""
    scope_blocked = _scope_blocked(scope)
    connection_blocked = _connection_blocked(connection_plan)
    modules: list[dict[str, object]] = []
    ran = 0
    warnings = 0
    blocking = 0
    for module in RUN_MODULES:
        run_status, proof_status = _module_status(repo_root, module)
        required = module in _REQUIRED_MODULES
        if run_status == "ran":
            ran += 1
        elif required:
            blocking += 1
        else:
            warnings += 1
        modules.append({
            "module_category": module,
            "required": required,
            "run_status_bucket": run_status,
            "proof_status_bucket": proof_status,
        })

    if scope_blocked or connection_blocked or blocking:
        state = "assessment_blocked"
        reason = "ASSESSMENT_RUN_FAILED"
    else:
        state = "assessment_complete"
        reason = "ASSESSMENT_RUN_READY"

    run: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "state": state,
        "assessment_phase_bucket": "run",
        "module_count": len(modules),
        "modules_ran": ran,
        "optional_missing_count": warnings,
        "blocking_missing_count": blocking,
        "scope_blocked": scope_blocked,
        "connection_blocked": connection_blocked,
        "modules": modules,
        "reason_codes": [reason],
        "limitations": [
            "run_orchestrates_existing_module_proofs_not_a_new_detection_engine",
            "module_statuses_are_source_free_buckets_only",
        ],
    }
    run["assessment_run_hash"] = hash_obj(
        {k: v for k, v in run.items() if k != "assessment_run_hash"})
    if find_forbidden_keys(run):
        run["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return run


def _scope_blocked(scope: object) -> bool:
    if isinstance(scope, dict):
        codes = cast("dict[str, object]", scope).get("reason_codes", [])
        if isinstance(codes, list):
            return "ASSESSMENT_SCOPE_INVALID" in [str(c) for c in cast("list[object]", codes)]
    return False


def _connection_blocked(plan: object) -> bool:
    if isinstance(plan, dict):
        return str(cast("dict[str, object]", plan).get("state")) == "assessment_blocked"
    return False


def validate_run(run: object) -> dict[str, object]:
    errors: list[str] = []
    if not isinstance(run, dict):
        return {"valid": False, "errors": ["run is not a mapping"],
                "reason_code": "ASSESSMENT_RUN_READY"}
    data = cast("dict[str, object]", run)
    if "modules" not in data:
        errors.append("missing modules")
    if not data.get("assessment_run_hash"):
        errors.append("missing assessment_run_hash")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok, "errors": errors,
        "reason_code": "PILOT_PRIVACY_VIOLATION" if forbidden else "ASSESSMENT_RUN_READY"}


def explain_run(run: object) -> str:
    if not isinstance(run, dict):
        return "Assessment run: unknown."
    data = cast("dict[str, object]", run)
    return (
        f"Assessment run: {data.get('state', 'unknown')} — "
        f"{data.get('modules_ran', 0)}/{data.get('module_count', 0)} modules ran "
        f"({data.get('blocking_missing_count', 0)} blocking, "
        f"{data.get('optional_missing_count', 0)} optional missing). "
        "Orchestrates existing module proofs; source-free buckets only."
    )
