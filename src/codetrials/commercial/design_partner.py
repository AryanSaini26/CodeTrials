"""v4.4.1 paid design-partner selection and Market Gate B scaffolding."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset

PAIR_SELECTION_CRITERIA: tuple[str, ...] = (
    "agent_vendor_has_enterprise_prospect",
    "vendor_pays_or_copays",
    "enterprise_policy_owner_available",
    "protected_action_defined",
    "technical_contacts_available",
    "end_of_pilot_decision_agreed",
    "data_boundary_accepted",
)

SCOPING_FIELDS: tuple[str, ...] = (
    "agent_category",
    "identity_source_category",
    "passport_profile",
    "event_stream_profile",
    "protected_workflow_category",
    "action_profile",
    "assurance_objectives",
    "failure_scenarios",
    "data_boundary",
    "deployment_model",
    "timeline",
    "support_responsibilities",
)

GATE_B_REQUIREMENTS: tuple[str, ...] = (
    "vendor_identified",
    "enterprise_identified",
    "technical_owners_identified",
    "decision_maker_identified",
    "scope_signed",
    "price_band_recorded",
    "payment_status_recorded",
    "success_criteria_accepted",
)


def design_partner_pair_template() -> dict[str, object]:
    """Return the source-free bilateral design-partner pair template."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "vendor_segment": "agent_vendor",
        "enterprise_segment": "enterprise_security",
        "criteria": {criterion: False for criterion in PAIR_SELECTION_CRITERIA},
        "preferred_structure": [
            "agent vendor has a real enterprise prospect",
            "vendor pays or co-pays",
            "enterprise supplies relying-party policy owner",
            "protected action is clearly defined",
            "both sides provide technical contacts",
            "end-of-pilot decision is agreed before kickoff",
        ],
        "private_storage": ".codetrials/commercial/private/proposals/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="design-partner-pair-template.json")
    return payload


def score_design_partner_pair(payload: Mapping[str, object]) -> dict[str, object]:
    """Score whether a source-free bilateral pair is ready for a paid proposal."""

    source_free_payload = dict(payload)
    assert_commercial_public_asset(source_free_payload, source="design-partner-pair-input.json")
    criteria_raw = source_free_payload.get("criteria")
    if not isinstance(criteria_raw, Mapping):
        raise ValueError("design-partner pair requires a criteria object")
    criteria = _bool_map(cast("Mapping[object, object]", criteria_raw), PAIR_SELECTION_CRITERIA)
    missing = [criterion for criterion, value in criteria.items() if not value]
    ready = not missing
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": _string_field(
            source_free_payload, "anonymous_pair_id", default="anon-pair-000"),
        "criteria": criteria,
        "passed_count": len(criteria) - len(missing),
        "required_count": len(criteria),
        "missing": missing,
        "ready_for_paid_proposal": ready,
        "decision": "select_for_paid_proposal" if ready else "continue_scoping_or_discovery",
        "human_selection_required": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="design-partner-pair-score.json")
    return result


def technical_scoping_template() -> dict[str, object]:
    """Return the technical scoping-session template for Ticket 041."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "freeze_before_proposal": {field: "unknown" for field in SCOPING_FIELDS},
        "required_scenarios": [
            "admit",
            "refuse",
            "approval",
            "replay",
            "degradation",
            "revocation",
            "recovery",
        ],
        "output": "paid_pilot_scope_candidate",
        "private_storage": ".codetrials/commercial/private/proposals/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="technical-scoping-template.json")
    return payload


def proposal_presentation_checklist() -> dict[str, object]:
    """Return the human-only paid proposal checklist for Ticket 042."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "required_sections": [
            "business problem",
            "pilot scope",
            "technical architecture",
            "deliverables",
            "success criteria",
            "responsibilities",
            "timeline",
            "price band",
            "payment schedule",
            "limitations",
            "annual decision",
        ],
        "legal_review_required": True,
        "private_storage": ".codetrials/commercial/private/proposals/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="proposal-presentation-checklist.json")
    return payload


def security_legal_review_tracker_template() -> dict[str, object]:
    """Return the human-owned security/legal review tracker for Ticket 043."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "tracked_categories": [
            "security questionnaire",
            "architecture review",
            "data-processing questions",
            "key-management questions",
            "hosting questions",
            "required changes",
            "contract comments",
            "final approval",
        ],
        "status_values": ["not_started", "in_progress", "blocked", "approved", "rejected"],
        "private_storage": ".codetrials/commercial/private/contract-status/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="security-legal-review-tracker.json")
    return payload


def commercial_commitment_checklist() -> dict[str, object]:
    """Return the hard commitment checklist for Ticket 044."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "do_not_begin_customer_specific_work": True,
        "acceptable_commitments": [
            "signed paid pilot",
            "purchase order",
            "paid initial invoice",
            "legally credible payment commitment",
        ],
        "required_before_customer_specific_implementation": [
            "signed scope",
            "payment commitment",
            "success criteria",
            "data boundary accepted",
        ],
        "private_storage": ".codetrials/commercial/private/contract-status/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="commercial-commitment-checklist.json")
    return payload


def market_gate_b_template() -> dict[str, object]:
    """Return the Market Gate B input template."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "requirements": {requirement: False for requirement in GATE_B_REQUIREMENTS},
        "payment_status_category": "unknown",
        "scope_status_category": "unknown",
        "success_criteria_status": "unknown",
        "private_storage": ".codetrials/commercial/private/contract-status/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="market-gate-b-template.json")
    return payload


def market_gate_b(payload: Mapping[str, object]) -> dict[str, object]:
    """Evaluate whether the paid pilot may begin."""

    source_free_payload = dict(payload)
    assert_commercial_public_asset(source_free_payload, source="market-gate-b-input.json")
    requirements_raw = source_free_payload.get("requirements")
    if not isinstance(requirements_raw, Mapping):
        raise ValueError("Market Gate B requires a requirements object")
    requirements = _bool_map(cast("Mapping[object, object]", requirements_raw), GATE_B_REQUIREMENTS)
    missing = [requirement for requirement, value in requirements.items() if not value]
    may_begin = not missing
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "gate": "market_gate_b",
        "anonymous_pair_id": _string_field(
            source_free_payload, "anonymous_pair_id", default="anon-pair-000"),
        "requirements": requirements,
        "missing": missing,
        "passed": may_begin,
        "decision": "pilot_may_begin" if may_begin else "pilot_blocked_until_commitment",
        "hard_boundary": (
            "No customer-specific implementation before signed scope and payment commitment."
        ),
        "human_approval_required": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="market-gate-b.json")
    return result


def phase8_summary() -> dict[str, object]:
    """Return a source-free Phase 8 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "select_and_close_paid_design_partner",
        "mixed_tickets": ["040", "041", "045"],
        "human_tickets": ["042", "043", "044"],
        "assets": [
            "design-partner pair template",
            "pair scoring",
            "technical scoping template",
            "proposal presentation checklist",
            "security/legal review tracker",
            "commercial commitment checklist",
            "Market Gate B evaluator",
        ],
        "pilot_cannot_begin_from_code_alone": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase8-summary.json")
    return summary


def write_design_partner_pack(out_dir: Path) -> Path:
    """Write Phase 8 design-partner selection and close artifacts."""

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "design-partner-pair-template.json": design_partner_pair_template(),
        "technical-scoping-template.json": technical_scoping_template(),
        "proposal-presentation-checklist.json": proposal_presentation_checklist(),
        "security-legal-review-tracker.json": security_legal_review_tracker_template(),
        "commercial-commitment-checklist.json": commercial_commitment_checklist(),
        "market-gate-b-template.json": market_gate_b_template(),
        "phase8-summary.json": phase8_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(out_dir / name, payload)
    return out_dir


def load_design_partner_payload(path: Path) -> dict[str, object]:
    """Load a source-free design-partner JSON object."""

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read design-partner JSON: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError("design-partner JSON must be an object")
    return cast("dict[str, object]", payload)


def _bool_map(raw: Mapping[object, object], required_keys: tuple[str, ...]) -> dict[str, bool]:
    result: dict[str, bool] = {}
    for key in required_keys:
        value = raw.get(key)
        if not isinstance(value, bool):
            raise ValueError(f"{key} must be true or false")
        result[key] = value
    return result


def _string_field(payload: Mapping[str, object], key: str, *, default: str) -> str:
    value = payload.get(key, default)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")
    return value


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
