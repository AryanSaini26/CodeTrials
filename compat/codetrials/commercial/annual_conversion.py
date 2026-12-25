"""v4.4.1 annual conversion and reference scaffolding."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset

ANNUAL_OPTIONS: tuple[str, ...] = (
    "vendor_assurance_subscription",
    "enterprise_assurance_receiver",
    "combined_bilateral_deployment",
    "additional_protected_workflows",
    "additional_business_units",
    "continuous_evidence_refresh",
    "annual_reassessment",
)

CONTRACT_FIELDS: tuple[str, ...] = (
    "proposed_acv_band",
    "included_workflows_bucket",
    "support_level",
    "deployment_responsibility",
    "renewal_term_bucket",
    "expansion_terms_bucket",
    "reference_permission_status",
    "procurement_status",
    "final_decision_status",
)

CASE_STUDY_FIELDS: tuple[str, ...] = (
    "customer_category",
    "initial_problem_category",
    "pilot_scope_category",
    "observed_integration_time_bucket",
    "observed_assurance_behavior_bucket",
    "observed_revocation_behavior_bucket",
    "operational_finding_bucket",
    "purchase_decision_bucket",
    "customer_approved_quote_status",
)

GATE_C_REQUIREMENTS: tuple[str, ...] = (
    "paid_pilot_completed",
    "executive_readout_delivered",
    "annual_decision_recorded",
)

STRONG_PROOF_REQUIREMENTS: tuple[str, ...] = (
    "annual_contract_signed",
    "reference_permission_granted",
    "second_prospect_same_motion",
)


def annual_options_template() -> dict[str, object]:
    """Return annual options that must be supported by observed pilot value."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "options": list(ANNUAL_OPTIONS),
        "rule": "offer only packages supported by observed pilot value",
        "private_storage": ".codetrials/commercial/private/contract-status/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="annual-options-template.json")
    return payload


def annual_contract_tracker_template() -> dict[str, object]:
    """Return the annual-contract negotiation tracker."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "anonymous_pair_id": "anon-pair-000",
        "fields": {field: "unknown" for field in CONTRACT_FIELDS},
        "do_not_record": ["names", "emails", "company names", "contract text", "legal comments"],
        "private_storage": ".codetrials/commercial/private/contract-status/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="annual-contract-tracker-template.json")
    return payload


def case_study_template() -> dict[str, object]:
    """Return the honest case-study template requiring written permission."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "written_permission_required": True,
        "fields": {field: "unknown" for field in CASE_STUDY_FIELDS},
        "forbidden_claims": [
            "fabricated ROI",
            "fabricated incidents prevented",
            "unapproved customer quote",
            "customer identity without permission",
        ],
        "private_storage": ".codetrials/commercial/private/customer-feedback/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="case-study-template.json")
    return payload


def market_gate_c_template() -> dict[str, object]:
    """Return the Market Gate C input template."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "requirements": {requirement: False for requirement in GATE_C_REQUIREMENTS},
        "strong_proof_requirements": {
            requirement: False for requirement in STRONG_PROOF_REQUIREMENTS
        },
        "private_storage": ".codetrials/commercial/private/contract-status/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="market-gate-c-template.json")
    return payload


def market_gate_c(payload: Mapping[str, object]) -> dict[str, object]:
    """Evaluate Market Gate C without fabricating commercial proof."""

    data = dict(payload)
    assert_commercial_public_asset(data, source="market-gate-c-input.json")
    requirements_raw = data.get("requirements")
    strong_raw = data.get("strong_proof_requirements")
    if not isinstance(requirements_raw, Mapping):
        raise ValueError("Market Gate C requires requirements")
    if not isinstance(strong_raw, Mapping):
        raise ValueError("Market Gate C requires strong_proof_requirements")
    requirements = _bool_map(cast("Mapping[object, object]", requirements_raw), GATE_C_REQUIREMENTS)
    strong_requirements = _bool_map(
        cast("Mapping[object, object]", strong_raw), STRONG_PROOF_REQUIREMENTS)
    missing = [key for key, value in requirements.items() if not value]
    strong_missing = [key for key, value in strong_requirements.items() if not value]
    commercial_proof = not missing
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "gate": "market_gate_c",
        "requirements": requirements,
        "strong_proof_requirements": strong_requirements,
        "commercial_proof": commercial_proof,
        "strong_commercial_proof": commercial_proof and not strong_missing,
        "missing": missing,
        "strong_missing": strong_missing,
        "decision": "commercial_proof_recorded" if commercial_proof else "continue_or_close_pilot",
        "human_decision_required": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="market-gate-c.json")
    return result


def phase11_summary() -> dict[str, object]:
    """Return a source-free Phase 11 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "annual_conversion_and_reference_creation",
        "human_tickets": ["056", "057"],
        "mixed_tickets": ["058", "059"],
        "assets": [
            "annual options template",
            "annual contract tracker",
            "honest case-study template",
            "Market Gate C evaluator",
        ],
        "annual_contract_not_created_by_code": True,
        "reference_not_claimed_without_permission": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase11-summary.json")
    return summary


def write_annual_conversion_pack(out_dir: Path) -> Path:
    """Write Phase 11 annual conversion and reference artifacts."""

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "annual-options-template.json": annual_options_template(),
        "annual-contract-tracker-template.json": annual_contract_tracker_template(),
        "case-study-template.json": case_study_template(),
        "market-gate-c-template.json": market_gate_c_template(),
        "phase11-summary.json": phase11_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(out_dir / name, payload)
    return out_dir


def load_annual_conversion_payload(path: Path) -> dict[str, object]:
    """Load a source-free annual-conversion JSON object."""

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read annual-conversion JSON: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError("annual-conversion JSON must be an object")
    return cast("dict[str, object]", payload)


def _bool_map(raw: Mapping[object, object], required_keys: tuple[str, ...]) -> dict[str, bool]:
    result: dict[str, bool] = {}
    for key in required_keys:
        value = raw.get(key)
        if not isinstance(value, bool):
            raise ValueError(f"{key} must be true or false")
        result[key] = value
    return result


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
