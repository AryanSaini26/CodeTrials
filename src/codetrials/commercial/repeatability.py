"""v4.4.1 repeatability and million-dollar path scaffolding."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset

REPEATABLE_PLAYBOOK_FIELDS: tuple[str, ...] = (
    "best_icp",
    "trigger_event",
    "economic_buyer",
    "technical_champion",
    "objections",
    "required_evidence",
    "integration_steps",
    "time_to_value_bucket",
    "pricing_structure",
    "pilot_structure",
    "conversion_path",
    "lost_reasons",
)

CUSTOMERS_TWO_THREE_CHECKS: tuple[str, ...] = (
    "same_offer",
    "same_buyer",
    "same_scope",
    "same_pricing_structure",
    "same_pilot_timeline",
    "same_success_criteria",
    "icp_change_supported_by_evidence",
)

ENGINEERING_WORK_CATEGORIES: tuple[str, ...] = (
    "core_reusable",
    "configuration",
    "integration_adapter",
    "customer_specific",
    "support",
    "documentation",
)

CHANNEL_PARTNER_REQUIREMENTS: tuple[str, ...] = (
    "named_opportunities",
    "joint_value_proposition",
    "commercial_responsibilities",
    "referral_or_reseller_model",
    "data_boundaries",
)

BOOTSTRAP_IF: tuple[str, ...] = (
    "pilots_fund_delivery",
    "pipeline_manageable",
    "product_capital_light",
    "founder_can_reach_repeatability",
)

CONSIDER_RAISE_IF: tuple[str, ...] = (
    "two_or_more_annual_customers",
    "pipeline_exceeds_delivery_capacity",
    "clear_market_window",
    "capital_accelerates_distribution",
    "specific_hiring_needs",
    "product_demand_proven",
)

ARR_SCENARIOS: tuple[dict[str, object], ...] = (
    {
        "scenario": "A",
        "enterprise_customers": 10,
        "enterprise_average_acv_cad": 100_000,
        "vendor_subscriptions": 0,
        "vendor_average_acv_cad": 0,
        "illustrative_arr_cad": 1_000_000,
    },
    {
        "scenario": "B",
        "enterprise_customers": 6,
        "enterprise_average_acv_cad": 125_000,
        "vendor_subscriptions": 10,
        "vendor_average_acv_cad": 30_000,
        "illustrative_arr_cad": 1_050_000,
    },
    {
        "scenario": "C",
        "enterprise_customers": 4,
        "enterprise_average_acv_cad": 175_000,
        "vendor_subscriptions": 10,
        "vendor_average_acv_cad": 40_000,
        "illustrative_arr_cad": 1_100_000,
    },
)


def repeatable_playbook_template() -> dict[str, object]:
    """Return the repeatable founder-led sales playbook template."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "fields": {field: "unknown" for field in REPEATABLE_PLAYBOOK_FIELDS},
        "rule": "convert pilot learning into a repeatable motion only from observed evidence",
        "private_storage": ".codetrials/commercial/private/customer-feedback/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="repeatable-playbook-template.json")
    return payload


def evaluate_repeatable_playbook(payload: Mapping[str, object]) -> dict[str, object]:
    """Evaluate whether the source-free playbook has enough evidence categories recorded."""

    data = dict(payload)
    assert_commercial_public_asset(data, source="repeatable-playbook-input.json")
    fields_raw = data.get("fields")
    if not isinstance(fields_raw, Mapping):
        raise ValueError("repeatable playbook requires fields")
    fields = cast("Mapping[object, object]", fields_raw)
    missing = [
        field
        for field in REPEATABLE_PLAYBOOK_FIELDS
        if not _known(fields.get(field))
    ]
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "ready_for_repeatable_motion": not missing,
        "missing": missing,
        "decision": "repeatable_motion_documented" if not missing else "continue_learning",
        "do_not_change_icp_without_evidence": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="repeatable-playbook-check.json")
    return result


def customers_two_three_checklist() -> dict[str, object]:
    """Return the human-owned checklist for customers two and three."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "checks": {check: False for check in CUSTOMERS_TWO_THREE_CHECKS},
        "instruction": "use the same motion unless evidence requires a change",
        "do_not_record": ["names", "emails", "contract text", "private call notes"],
        "private_storage": ".codetrials/commercial/private/pipeline.json",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="customers-two-three-checklist.json")
    return payload


def engineering_work_template() -> dict[str, object]:
    """Return the delivery-work classification template."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "categories": list(ENGINEERING_WORK_CATEGORIES),
        "entries": [],
        "scale_rule": "scale only if customer-specific work is below approximately thirty percent",
        "private_storage": ".codetrials/commercial/private/pilot-observations/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="engineering-work-template.json")
    return payload


def measure_customer_specific_work(payload: Mapping[str, object]) -> dict[str, object]:
    """Measure customer-specific delivery work from source-free categories and hours."""

    data = dict(payload)
    assert_commercial_public_asset(data, source="engineering-work-input.json")
    raw_entries = data.get("entries")
    entries = cast("list[object]", raw_entries) if isinstance(raw_entries, list) else []
    hours_by_category: defaultdict[str, float] = defaultdict(float)
    entry_count_by_category: Counter[str] = Counter()
    total_hours = 0.0
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        row = cast("Mapping[object, object]", entry)
        category = str(row.get("category", "unknown"))
        if category not in ENGINEERING_WORK_CATEGORIES:
            category = "unknown"
        hours = _float(row.get("hours", 0.0))
        if hours < 0:
            raise ValueError("hours must be non-negative")
        hours_by_category[category] += hours
        entry_count_by_category[category] += 1
        total_hours += hours
    customer_specific_hours = float(hours_by_category["customer_specific"])
    percentage = 0.0 if total_hours == 0 else round(customer_specific_hours / total_hours * 100, 2)
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "total_hours": round(total_hours, 2),
        "hours_by_category": dict(sorted(hours_by_category.items())),
        "entry_count_by_category": dict(sorted(entry_count_by_category.items())),
        "customer_specific_hours": round(customer_specific_hours, 2),
        "customer_specific_percentage": percentage,
        "scale_ready": total_hours > 0 and percentage < 30.0,
        "decision": (
            "scale_motion" if total_hours > 0 and percentage < 30.0 else "reduce_custom_work"
        ),
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="customer-specific-work.json")
    return result


def channel_partnership_checklist() -> dict[str, object]:
    """Return the human-owned one-channel partnership test checklist."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "partner_types": [
            "ai_security_consultancy",
            "devsecops_consultancy",
            "identity_integrator",
            "cloud_security_consultancy",
            "mcp_implementation_partner",
        ],
        "requirements": {requirement: False for requirement in CHANNEL_PARTNER_REQUIREMENTS},
        "private_storage": ".codetrials/commercial/private/partner-notes/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="channel-partnership-checklist.json")
    return payload


def capital_decision_framework() -> dict[str, object]:
    """Return the bootstrap-versus-raise framework without making a funding recommendation."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "bootstrap_if": list(BOOTSTRAP_IF),
        "consider_raise_if": list(CONSIDER_RAISE_IF),
        "hard_rule": "do not raise solely to continue building features",
        "decision": "insufficient_field_evidence",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="capital-decision-framework.json")
    return payload


def million_arr_model() -> dict[str, object]:
    """Return the labelled illustrative CAD one-million ARR planning scenarios."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "planning_only": True,
        "not_forecast": True,
        "not_achieved_revenue": True,
        "currency": "CAD",
        "scenarios": [dict(scenario) for scenario in ARR_SCENARIOS],
        "rule": "planning scenarios only; validate with real annual contracts before scaling",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="million-arr-model.json")
    return payload


def phase12_summary() -> dict[str, object]:
    """Return a source-free Phase 12 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "repeatability_and_million_dollar_path",
        "code_tickets": ["060"],
        "mixed_tickets": ["062", "065"],
        "human_tickets": ["061", "063", "064"],
        "assets": [
            "repeatable playbook template and evaluator",
            "customers two and three checklist",
            "customer-specific work measurement",
            "channel partnership checklist",
            "capital decision framework",
            "illustrative CAD one-million ARR scenarios",
        ],
        "human_work_not_completed": [
            "customers two and three",
            "channel partnership",
            "bootstrap versus raise decision",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase12-summary.json")
    return summary


def write_repeatability_pack(out_dir: Path) -> Path:
    """Write Phase 12 repeatability and scaling-planning artifacts."""

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "repeatable-playbook-template.json": repeatable_playbook_template(),
        "customers-two-three-checklist.json": customers_two_three_checklist(),
        "engineering-work-template.json": engineering_work_template(),
        "channel-partnership-checklist.json": channel_partnership_checklist(),
        "capital-decision-framework.json": capital_decision_framework(),
        "million-arr-model.json": million_arr_model(),
        "phase12-summary.json": phase12_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(out_dir / name, payload)
    return out_dir


def load_repeatability_payload(path: Path) -> dict[str, object]:
    """Load a source-free repeatability JSON object."""

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read repeatability JSON: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError("repeatability JSON must be an object")
    return cast("dict[str, object]", payload)


def _known(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() not in {"", "unknown", "n/a", "none"}
    if isinstance(value, list):
        items = cast("list[object]", value)
        return len(items) > 0
    if isinstance(value, dict):
        mapping = cast("dict[object, object]", value)
        return len(mapping) > 0
    return True


def _float(value: object) -> float:
    if isinstance(value, bool):
        raise ValueError("hours must be numeric")
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError as error:
            raise ValueError("hours must be numeric") from error
    raise ValueError("hours must be numeric")


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
