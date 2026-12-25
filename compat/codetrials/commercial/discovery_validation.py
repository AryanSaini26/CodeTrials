"""v4.4.1 discovery and market-validation scaffolding.

The module creates source-free discovery guides and scoring artifacts. It never records real names,
emails, organizations, call notes, or deal details; those remain in private commercial storage.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from statistics import mean
from typing import Literal, cast

from codetrials.commercial.privacy import assert_commercial_public_asset

ScoreDimension = Literal[
    "pain_severity",
    "pain_recency",
    "business_consequence",
    "current_workaround",
    "buyer_authority",
    "budget_availability",
    "deployment_timeline",
    "technical_fit",
    "willingness_to_pilot",
    "willingness_to_pay",
]

SCORE_DIMENSIONS: tuple[ScoreDimension, ...] = (
    "pain_severity",
    "pain_recency",
    "business_consequence",
    "current_workaround",
    "buyer_authority",
    "budget_availability",
    "deployment_timeline",
    "technical_fit",
    "willingness_to_pilot",
    "willingness_to_pay",
)

PERSONAS: tuple[str, ...] = ("agent_vendor", "enterprise_security", "security_expert")


def vendor_discovery_guide() -> dict[str, object]:
    """Return the v4.4.1 agent-vendor discovery guide."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "persona": "agent_vendor",
        "goal": (
            "Learn whether enterprise agent-security evidence is blocking a real deal or "
            "deployment, and whether a narrow paid assurance pilot is credible."
        ),
        "questions": [
            "What was the most recent enterprise security objection you heard about agent access?",
            "Which category of deal or deployment did it affect?",
            "What evidence did the enterprise ask you to provide?",
            "Which integrations mattered: GitHub, CI, MCP, IAM, internal APIs, or A2A?",
            "What workaround do you use today when the security team is not satisfied?",
            "Which role owns the security concern?",
            "Which role owns budget for unblocking the deployment?",
            "How much calendar time did the objection add?",
            "What revenue-band or strategic consequence did the delay create?",
            "Would you introduce the enterprise security owner for a joint sandbox pilot?",
            "Would you pay or co-pay for an independent readiness assessment or pilot?",
        ],
        "do_not_collect": [
            "real names in public artifacts",
            "emails",
            "company names",
            "deal names",
            "repository names",
            "source code",
            "customer-specific logs",
        ],
        "next_step_if_strong": "technical_followup_or_paid_assessment_scope",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="vendor-discovery-guide.json")
    return payload


def enterprise_discovery_guide() -> dict[str, object]:
    """Return the v4.4.1 enterprise/security discovery guide."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "persona": "enterprise_security",
        "goal": (
            "Learn whether third-party or internal AI coding agents need independent assurance "
            "before a protected enterprise action is enabled."
        ),
        "questions": [
            "Which categories of coding or developer agents are currently enabled or evaluated?",
            "Which protected resources could those agents touch?",
            "How does agent approval work today?",
            "Which identity controls are required before access is approved?",
            "What security evidence do vendors need to provide?",
            "Which GitHub, IAM, MCP, or platform controls already exist?",
            "What evidence gaps remain after questionnaires or architecture review?",
            "Which incident categories worry the team most?",
            "Which role would operate a relying-party policy or enforcement control?",
            "Which role owns budget for this category of control?",
            "Would a source-free sandbox pilot be useful for one protected workflow?",
        ],
        "do_not_collect": [
            "protected resource names in public artifacts",
            "internal system names",
            "real account names",
            "emails",
            "source code",
            "raw security incidents",
        ],
        "next_step_if_strong": "sandbox_pilot_scope",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="enterprise-discovery-guide.json")
    return payload


def discovery_scorecard_template() -> dict[str, object]:
    """Return the source-free scorecard template for one qualified discovery call."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_interview_id": "anon-interview-000",
        "persona": "agent_vendor",
        "qualified_buyer_profile": False,
        "scores": {dimension: None for dimension in SCORE_DIMENSIONS},
        "evidence_flags": {
            "meaningful_current_problem": False,
            "technical_followup_requested": False,
            "named_deployment_or_deal": False,
            "credible_budget_path": False,
        },
        "category_buckets": {
            "pain_category": "unknown",
            "objection_category": "unknown",
            "integration_category": "unknown",
            "pricing_band": "unknown",
            "next_step_category": "unknown",
        },
        "private_storage": ".codetrials/commercial/private/call-notes/",
        "privacy": "public scorecards store categories and booleans only",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="discovery-scorecard-template.json")
    return payload


def interview_execution_checklist() -> dict[str, object]:
    """Return the human-only interview execution checklist for Ticket 037."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "minimum_qualified_interviews": 20,
        "required_mix": {
            "agent_vendor": 10,
            "enterprise_or_security_expert": 10,
        },
        "non_counting_calls": [
            "friends outside the buyer profile",
            "generic networking without agent-security pain",
            "conversations without enough evidence to score",
        ],
        "private_storage": ".codetrials/commercial/private/call-notes/",
        "public_artifact_boundary": "aggregate counts and source-free scorecards only",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="interview-execution-checklist.json")
    return payload


def score_discovery_call(payload: Mapping[str, object]) -> dict[str, object]:
    """Score one source-free discovery call."""

    source_free_payload = dict(payload)
    assert_commercial_public_asset(source_free_payload, source="discovery-call-score-input.json")
    persona = _string_field(source_free_payload, "persona", default="agent_vendor")
    if persona not in PERSONAS:
        raise ValueError(f"persona must be one of: {', '.join(PERSONAS)}")
    scores_raw = source_free_payload.get("scores")
    if not isinstance(scores_raw, Mapping):
        raise ValueError("scorecard requires a scores object")
    scores = _validated_scores(cast("Mapping[object, object]", scores_raw))
    flags = _evidence_flags(source_free_payload, scores)
    total = sum(scores.values())
    max_total = 5 * len(SCORE_DIMENSIONS)
    percentage = round((total / max_total) * 100, 1)
    qualification = _qualification(percentage, flags)
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_interview_id": _string_field(
            source_free_payload, "anonymous_interview_id", default="anon-interview-000"),
        "persona": persona,
        "qualified_buyer_profile": bool(source_free_payload.get("qualified_buyer_profile", False)),
        "scores": scores,
        "total_score": total,
        "max_score": max_total,
        "score_percent": percentage,
        "qualification": qualification,
        "evidence_flags": flags,
        "recommended_next_step": _recommended_next_step(qualification, flags),
        "privacy": "source-free score result; private call notes remain outside repository",
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="discovery-call-score-result.json")
    return result


def market_gate_a(scorecards: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Evaluate Market Gate A from source-free scored interviews."""

    scored = [
        score_discovery_call(card) if "total_score" not in card else _normalize_result(card)
        for card in scorecards
    ]
    qualified = [card for card in scored if bool(card.get("qualified_buyer_profile", False))]
    vendor_count = sum(1 for card in qualified if card["persona"] == "agent_vendor")
    enterprise_count = sum(
        1 for card in qualified if card["persona"] in ("enterprise_security", "security_expert"))
    meaningful_count = _flag_count(scored, "meaningful_current_problem")
    followup_count = _flag_count(scored, "technical_followup_requested")
    named_count = _flag_count(scored, "named_deployment_or_deal")
    budget_count = _flag_count(scored, "credible_budget_path")
    thresholds: dict[str, dict[str, int]] = {
        "meaningful_current_problem": {"required": 5, "actual": meaningful_count},
        "technical_followup_requested": {"required": 3, "actual": followup_count},
        "named_deployment_or_deal": {"required": 2, "actual": named_count},
        "credible_budget_path": {"required": 1, "actual": budget_count},
    }
    passed = all(
        threshold["actual"] >= threshold["required"]
        for threshold in thresholds.values()
    )
    interviews_complete = len(qualified) >= 20 and vendor_count >= 10 and enterprise_count >= 10
    if passed:
        decision = "continue_to_design_partner_selection"
    elif len(qualified) >= 40 and budget_count == 0:
        decision = "stop_startup_expansion"
    else:
        decision = "revise_icp_message_or_offer"
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "gate": "market_gate_a",
        "qualified_interviews": len(qualified),
        "agent_vendor_interviews": vendor_count,
        "enterprise_or_security_expert_interviews": enterprise_count,
        "interview_mix_complete": interviews_complete,
        "thresholds": thresholds,
        "passed": passed,
        "decision": decision,
        "average_score_percent": round(mean(_score_percent(card) for card in scored), 1)
        if scored else 0.0,
        "human_decision_required": True,
        "failure_guidance": [
            "do_not_build_more_product",
            "revise_icp_message_or_offer",
            "conduct_another_twenty_interviews",
            "stop_if_forty_qualified_interviews_show_no_credible_willingness_to_pay",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="market-gate-a.json")
    return result


def phase7_summary() -> dict[str, object]:
    """Return a source-free Phase 7 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "discovery_and_market_validation",
        "code_tickets": ["035", "036"],
        "mixed_tickets": ["038", "039"],
        "human_tickets": ["037"],
        "assets": [
            "vendor discovery guide",
            "enterprise discovery guide",
            "discovery scorecard",
            "interview execution checklist",
            "Market Gate A evaluator",
        ],
        "human_interviews_not_completed_by_code": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase7-summary.json")
    return summary


def write_discovery_pack(out_dir: Path) -> Path:
    """Write v4.4.1 discovery and market-validation assets."""

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "vendor-discovery-guide.json": vendor_discovery_guide(),
        "enterprise-discovery-guide.json": enterprise_discovery_guide(),
        "discovery-scorecard-template.json": discovery_scorecard_template(),
        "interview-execution-checklist.json": interview_execution_checklist(),
        "phase7-summary.json": phase7_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(out_dir / name, payload)
    return out_dir


def load_scorecards(path: Path) -> list[dict[str, object]]:
    """Load a source-free scorecard JSON file or list of files."""

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read discovery scorecards: {error}") from error
    if isinstance(payload, list):
        raw_cards = cast("list[object]", payload)
        cards: list[dict[str, object]] = []
        for card in raw_cards:
            if not isinstance(card, dict):
                raise ValueError("all scorecard entries must be objects")
            cards.append(cast("dict[str, object]", card))
        if len(cards) != len(raw_cards):
            raise ValueError("all scorecard entries must be objects")
        return cards
    if isinstance(payload, dict):
        return [cast("dict[str, object]", payload)]
    raise ValueError("scorecard JSON must be an object or list of objects")


def _validated_scores(scores_raw: Mapping[object, object]) -> dict[str, int]:
    scores: dict[str, int] = {}
    for dimension in SCORE_DIMENSIONS:
        value = scores_raw.get(dimension)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > 5:
            raise ValueError(f"{dimension} must be an integer from 0 to 5")
        scores[dimension] = value
    return scores


def _evidence_flags(payload: Mapping[str, object], scores: Mapping[str, int]) -> dict[str, bool]:
    raw_flags = payload.get("evidence_flags")
    if isinstance(raw_flags, Mapping):
        flags_source = cast("Mapping[object, object]", raw_flags)
    else:
        flags_source: Mapping[object, object] = {}
    meaningful = (
        scores["pain_severity"] >= 4
        and scores["pain_recency"] >= 3
        and scores["business_consequence"] >= 3
    )
    budget = scores["budget_availability"] >= 3 and scores["buyer_authority"] >= 3
    return {
        "meaningful_current_problem": bool(
            flags_source.get("meaningful_current_problem", meaningful)) or meaningful,
        "technical_followup_requested": bool(
            flags_source.get("technical_followup_requested", False)),
        "named_deployment_or_deal": bool(flags_source.get("named_deployment_or_deal", False)),
        "credible_budget_path": bool(flags_source.get("credible_budget_path", budget)) or budget,
    }


def _qualification(score_percent: float, flags: Mapping[str, bool]) -> str:
    if (
        score_percent >= 80
        and flags["meaningful_current_problem"]
        and flags["credible_budget_path"]
        and flags["technical_followup_requested"]
    ):
        return "strong_pilot_candidate"
    if score_percent >= 65 and flags["meaningful_current_problem"]:
        return "qualified_problem"
    if score_percent >= 45:
        return "continue_discovery"
    return "not_qualified"


def _recommended_next_step(qualification: str, flags: Mapping[str, bool]) -> str:
    if qualification == "strong_pilot_candidate":
        return "technical_followup_and_paid_scope"
    if qualification == "qualified_problem" and flags["named_deployment_or_deal"]:
        return "technical_followup"
    if qualification == "continue_discovery":
        return "ask_for_specific_blocker_or_buyer"
    return "nurture_or_close_lost"


def _normalize_result(payload: Mapping[str, object]) -> dict[str, object]:
    result = dict(payload)
    assert_commercial_public_asset(result, source="market-gate-a-input.json")
    flags = result.get("evidence_flags")
    if not isinstance(flags, Mapping):
        raise ValueError("scored interview requires evidence_flags")
    for key in (
        "meaningful_current_problem",
        "technical_followup_requested",
        "named_deployment_or_deal",
        "credible_budget_path",
    ):
        if key not in flags:
            raise ValueError(f"scored interview missing evidence flag: {key}")
    if "score_percent" not in result:
        raise ValueError("scored interview requires score_percent")
    return result


def _score_percent(card: Mapping[str, object]) -> float:
    value = card.get("score_percent")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("scored interview requires numeric score_percent")
    return float(value)


def _flag_count(scorecards: Sequence[Mapping[str, object]], flag: str) -> int:
    count = 0
    for card in scorecards:
        flags = card.get("evidence_flags")
        if isinstance(flags, Mapping) and bool(
            cast("Mapping[object, object]", flags).get(flag, False)
        ):
            count += 1
    return count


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
