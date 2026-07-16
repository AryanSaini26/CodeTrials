"""Assessment-to-contract conversion (Trials 021-024).

Makes the v4.0-to-v4.1 handoff automatic: extract an immutable source-free baseline from a completed
assessment and the available evidence adapters, recommend only objectives backed by a supported
adapter, and build a buyer-readable contract proposal. It never implies buyer agreement — activation
is always explicit.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.contracts.adapters import collect
from codetrials.contracts.common import find_forbidden_keys, hash_obj
from codetrials.contracts.objectives import definition_for
from codetrials.contracts.profiles import build_contract, build_objective, profile_objectives

SCHEMA_VERSION = "1.0"


def build_baseline(repo_root: Path, *, label: str = "local_demo") -> dict[str, object]:
    """Build an immutable source-free baseline from the assessment and available evidence."""
    evidence = collect(repo_root)
    connected = [name for name, summary in evidence.items() if summary.present]
    from codetrials.pilot_appliance.store import ASSESSMENT_STORE, latest_dict

    findings = latest_dict(ASSESSMENT_STORE, repo_root, "assessment-findings.json")
    scope_text = ASSESSMENT_STORE.load_latest(repo_root, "assessment-scope.yaml")
    proof = latest_dict(ASSESSMENT_STORE, repo_root, "assessment-proof.json")
    baseline: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "connected_evidence_categories": connected,
        "connected_count": len(connected),
        "assessment_present": scope_text is not None,
        "assessment_proof_status": str(_get(proof, "proof_status", "unknown")),
        "finding_count_bucket": str(_get(findings, "finding_count_bucket", "none")),
        "top_priority_bucket": str(_get(findings, "top_priority_bucket", "none")),
        "unresolved_gap_categories": [
            name for name, summary in evidence.items()
            if not summary.present or summary.proof_status_bucket == "invalid"],
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": ["baseline_is_source_free_and_immutable_once_recorded"],
    }
    baseline["baseline_hash"] = hash_obj(
        {k: v for k, v in baseline.items() if k != "baseline_hash"})
    if find_forbidden_keys(baseline):
        baseline["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return baseline


def recommend_objectives(
    repo_root: Path, profile: str = "continuous-assurance",
) -> dict[str, object]:
    """Recommend objectives backed by a supported adapter with available evidence."""
    evidence = collect(repo_root)
    required: list[str] = []
    recommended: list[str] = []
    optional: list[str] = []
    for objective_id in profile_objectives(profile):
        template = build_objective(objective_id)
        if template is None:
            continue
        definition = definition_for(str(template["evaluation"]))
        if definition is None:
            continue  # never recommend an objective without a supported adapter
        summary = evidence.get(definition.adapter)
        if summary is not None and summary.present:
            (required if definition.adapter in ("identity", "control_tower")
             else recommended).append(objective_id)
        else:
            optional.append(objective_id)
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "profile": profile,
        "required_objectives": required,
        "recommended_objectives": recommended,
        "optional_objectives": optional,
        "reason_codes": ["CONTRACT_COMPILED"],
        "limitations": [
            "recommendations_never_include_objectives_without_a_supported_adapter",
            "activation_is_always_explicit_never_implied",
        ],
    }


def contract_from_assessment(
    repo_root: Path, *, profile: str = "continuous-assurance", label: str = "local_demo",
) -> dict[str, object]:
    """Build a proposed contract from a completed assessment, keeping only supported objectives."""
    recommendation = recommend_objectives(repo_root, profile)
    keep = set(
        cast("list[str]", recommendation["required_objectives"])
        + cast("list[str]", recommendation["recommended_objectives"])
        + cast("list[str]", recommendation["optional_objectives"]))
    contract = build_contract(profile, label=label)
    objectives = cast("list[object]", contract["objectives"])
    contract["objectives"] = [
        o for o in objectives
        if isinstance(o, dict) and str(cast("dict[str, object]", o).get("id")) in keep]
    contract["contract_id"] = hash_obj(
        {k: v for k, v in contract.items() if k != "contract_id"})
    return contract


def build_proposal(repo_root: Path, profile: str = "continuous-assurance") -> dict[str, object]:
    """Build a buyer-readable source-free contract proposal."""
    baseline = build_baseline(repo_root)
    recommendation = recommend_objectives(repo_root, profile)
    proposal: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "profile": profile,
        "baseline": baseline,
        "proposed_objectives": recommendation,
        "review_frequency": "monthly",
        "executive_review_frequency": "quarterly",
        "explicit_exclusions": [
            "no_source_code_prompts_logs_or_diffs_are_stored",
            "no_guarantee_of_security",
            "no_compliance_certification",
        ],
        "commercial_package_category": (
            "continuous-assurance" if profile != "enterprise" else "enterprise-assurance"),
        "next_steps": [
            "review_and_version_the_contract",
            "record_an_approval_category",
            "run_the_first_assurance_evaluation",
        ],
        "reason_codes": ["CONTRACT_COMPILED"],
        "limitations": ["proposal_is_source_free_and_implies_no_agreement"],
    }
    proposal["proposal_hash"] = hash_obj(
        {k: v for k, v in proposal.items() if k != "proposal_hash"})
    if find_forbidden_keys(proposal):
        proposal["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return proposal


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default
