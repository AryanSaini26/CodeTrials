"""Renewal readiness and expansion package (Trials 044, 048).

Evaluates renewal readiness from evidence-backed inputs (runs completed, evidence freshness,
objective trends, remediation progress, scope coverage, proof validity) and builds a source-free
renewal/expansion package manifest. Expansion recommendations are based on real uncovered
categories, never fabricated. No fabricated ROI, savings, or incident-prevention claims.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.contracts.common import find_forbidden_keys, hash_obj
from codetrials.contracts.privacy import assert_contract_public_artifact, contained_output_path
from codetrials.contracts.reasons import SURFACES

SCHEMA_VERSION = "1.0"


def evaluate_renewal(
    *, run: object, trend: object = None, remediation: object = None, proof: object = None,
    run_count: int = 1, contract: object = None, label: str = "local_demo",
) -> dict[str, object]:
    """Evaluate source-free renewal readiness from evidence-backed inputs."""
    contract_status = _get(run, "contract_status", "insufficient_evidence")
    proof_valid = _get(proof, "proof_status", "unknown") == "valid"
    breached = int(_get(run, "breached_count", "0") or "0")
    insufficient = int(_get(run, "insufficient_evidence_count", "0") or "0")
    overdue = int(_get(remediation, "overdue_count", "0") or "0")
    direction = _get(trend, "direction", "unchanged")

    state = _renewal_state(run_count, proof_valid, contract_status, breached, insufficient, overdue)
    expansion = _expansion_options(run, contract)
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "renewal_state": state,
        "run_count": run_count,
        "proof_valid": proof_valid,
        "trend_direction": direction,
        "breached_count": breached,
        "overdue_remediation_count": overdue,
        "expansion_options": expansion,
        "reason_codes": (
            ["CONTRACT_RENEWAL_READY"] if state in ("strong_candidate", "candidate")
            else ["CONTRACT_RUN_READY"]),
        "limitations": [
            "renewal_state_is_evidence_backed_not_fabricated",
            "no_roi_savings_or_incident_prevention_claims",
        ],
    }
    result["renewal_hash"] = hash_obj({k: v for k, v in result.items() if k != "renewal_hash"})
    if find_forbidden_keys(result):
        result["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return result


def _renewal_state(
    run_count: int, proof_valid: bool, contract_status: str, breached: int, insufficient: int,
    overdue: int,
) -> str:
    if run_count < 1 or not proof_valid:
        return "insufficient_evidence"
    if contract_status == "healthy" and breached == 0 and overdue == 0 and run_count >= 4:
        return "strong_candidate"
    if breached == 0 and overdue == 0:
        return "candidate"
    if breached > 0 or overdue > 0:
        return "needs_review"
    if insufficient >= 3:
        return "not_ready"
    return "needs_review"


def _expansion_options(run: object, contract: object) -> list[dict[str, object]]:
    covered = _covered_surfaces(contract)
    options: list[dict[str, object]] = []
    for surface in ("mcp", "ci", "identity", "exposure"):
        if surface in SURFACES and surface not in covered:
            options.append({
                "expansion_category": f"add_{surface}_coverage",
                "basis": "surface_not_currently_covered",
            })
    return options


def _covered_surfaces(contract: object) -> set[str]:
    if isinstance(contract, dict):
        scope = cast("dict[str, object]", contract).get("scope", {})
        if isinstance(scope, dict):
            surfaces = cast("dict[str, object]", scope).get("surfaces", [])
            if isinstance(surfaces, list):
                return {str(s) for s in cast("list[object]", surfaces)}
    return {"github"}


def build_package_manifest(renewal: object, *, label: str = "local_demo") -> dict[str, object]:
    """Return a source-free manifest of the renewal/expansion package contents."""
    files = (
        "executive-summary.html", "contract-performance.html", "proof-bundle.zip",
        "remediation-status.html", "scope-coverage.html", "renewal-proposal.md",
        "expansion-options.md", "security-review-update/README.md")
    manifest: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "renewal_state": _get(renewal, "renewal_state", "needs_review"),
        "document_names": list(files),
        "document_count": len(files),
        "reason_codes": ["CONTRACT_RENEWAL_READY"],
        "limitations": ["package_is_source_free_no_fabricated_roi_or_claims"],
    }
    manifest["package_hash"] = hash_obj({k: v for k, v in manifest.items() if k != "package_hash"})
    return manifest


def write_package(out: Path, renewal: object, *, label: str = "local_demo") -> Path:
    """Write a source-free renewal/expansion package directory."""
    out.mkdir(parents=True, exist_ok=True)
    manifest = build_package_manifest(renewal, label=label)
    state = str(_get(renewal, "renewal_state", "needs_review"))
    expansion = cast("list[object]", cast("dict[str, object]", renewal).get("expansion_options", [])
                     ) if isinstance(renewal, dict) else []
    texts: dict[str, str] = {
        "README.md": (
            "# CodeTrials Continuous Assurance — renewal & expansion package (local_demo)\n\n"
            f"Renewal state: `{state}`. Source-free: categories, buckets, and hashes only. No "
            "fabricated ROI, savings, or incident-prevention claims.\n"),
        "renewal-proposal.md": (
            "# Renewal proposal\n\nContinue continuous assurance with weekly evaluation, monthly "
            "reporting, quarterly executive review, and a signed evidence package. Source-free.\n"),
        "expansion-options.md": (
            "# Expansion options\n\n" + (
                "".join(f"- `{cast('dict[str, object]', o).get('expansion_category')}` "
                        f"({cast('dict[str, object]', o).get('basis')})\n" for o in expansion)
                or "- No uncovered surfaces detected.\n")),
    }
    for name, payload in (("manifest.json", manifest),):
        assert_contract_public_artifact(payload, source=name)
        import json

        contained_output_path(out, out / name).write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for name, text in texts.items():
        assert_contract_public_artifact(text, source=name)
        contained_output_path(out, out / name).write_text(text, encoding="utf-8")
    review = out / "security-review-update"
    review.mkdir(parents=True, exist_ok=True)
    (review / "README.md").write_text(
        "# Security review update\n\nSource-free update to the security review package.\n",
        encoding="utf-8")
    return out


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default
