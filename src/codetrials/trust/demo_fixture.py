"""Trust Center deterministic demo fixtures (Phase 32).

Builds a full, deterministic Trust Center run for a named scenario: synthetic evidence index ->
freshness -> inventory -> coverage -> control evaluation -> framework map -> trust score -> gaps ->
roadmap -> questionnaire -> answers -> trust center -> OSCAL export -> signed proof. No disk scan,
no network. Reused by the benchmark suite, demo pack, and pilot package.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from codetrials.trust.answer import answer_questionnaire
from codetrials.trust.answer import render_markdown as render_answers_md
from codetrials.trust.center import build_center_data
from codetrials.trust.center import render_html as render_center_html
from codetrials.trust.common import sign_canonical
from codetrials.trust.control_eval import evaluate_controls
from codetrials.trust.coverage import analyze_coverage
from codetrials.trust.framework_map import map_framework
from codetrials.trust.freshness import compute_freshness
from codetrials.trust.gaps import analyze_gaps
from codetrials.trust.inventory import build_inventory
from codetrials.trust.oscal import export_oscal
from codetrials.trust.proof import build_proof, verify_proof
from codetrials.trust.questionnaire import generate_questionnaire
from codetrials.trust.report import build_report_data
from codetrials.trust.roadmap import generate_roadmap
from codetrials.trust.score import score_trust

DEMO_SCENARIOS: tuple[str, ...] = (
    "ai-agent-governance-review",
    "missing-evidence-gaps",
    "customer-security-review",
)

# Scenario -> source systems that have valid, fresh proofs.
_SCENARIO_SOURCES: dict[str, tuple[str, ...]] = {
    "ai-agent-governance-review": (
        "gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph", "agentops"),
    "missing-evidence-gaps": ("gateway", "enterprise"),
    "customer-security-review": ("gateway", "enterprise", "adr", "redteam"),
}

_EXPECTED_SCORE: dict[str, str] = {
    "ai-agent-governance-review": "medium",
    "missing-evidence-gaps": "low",
    "customer-security-review": "medium",
}


def _synthetic_index(scenario: str) -> dict[str, object]:
    sources = _SCENARIO_SOURCES.get(scenario, ())
    created = datetime.now(UTC).isoformat()
    entries: list[dict[str, object]] = []
    for source in sources:
        body = {"proof_id": f"p_{source}", "created_at": created, "x": source}
        entries.append({
            "evidence_id": f"e_{source}_proof",
            "source_system": source,
            "evidence_category": "proof",
            "artifact_name": f"{source}-proof.json",
            "artifact_hash": f"h_{source}_proof",
            "proof_status": "valid" if sign_canonical(body) else "unknown",
            "created_at": created,
            "freshness_bucket": "fresh",
        })
    if "enterprise" in sources:
        entries.append({
            "evidence_id": "e_enterprise_audit", "source_system": "enterprise",
            "evidence_category": "audit_log", "artifact_name": "audit-log.jsonl",
            "artifact_hash": "h_audit", "proof_status": "unknown", "created_at": created,
            "freshness_bucket": "fresh"})
    if "gateway" in sources:
        entries.append({
            "evidence_id": "e_gateway_policy", "source_system": "gateway",
            "evidence_category": "policy", "artifact_name": "gateway-policy.yaml",
            "artifact_hash": "h_policy", "proof_status": "unknown", "created_at": created,
            "freshness_bucket": "fresh"})
    if "adr" in sources:
        entries.append({
            "evidence_id": "e_adr_incident", "source_system": "adr",
            "evidence_category": "incident", "artifact_name": "adr-incidents.json",
            "artifact_hash": "h_incident", "proof_status": "unknown", "created_at": created,
            "freshness_bucket": "fresh"})
    return {
        "schema_version": "1.0",
        "kind": "trust_evidence_index",
        "state": "trust_evidence_indexed",
        "evidence_count": len(entries),
        "proof_count": len(sources),
        "valid_proofs": len(sources),
        "invalid_proofs": 0,
        "entries": entries,
    }


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a deterministic, fully-signed Trust Center demo fixture for ``scenario``."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")
    index = _synthetic_index(scenario)
    freshness = compute_freshness(index, now=datetime.now(UTC))
    inventory = build_inventory(index)
    coverage = analyze_coverage(inventory)
    evaluation = evaluate_controls(index, freshness)
    framework = map_framework("iso-42001", evaluation)
    score = score_trust(evaluation, inventory_coverage=coverage, freshness=freshness,
                        framework_map=framework)
    gaps = analyze_gaps(evaluation, inventory=inventory, freshness=freshness)
    roadmap = generate_roadmap(gaps)
    questionnaire = generate_questionnaire("customer-security-review")
    answers = answer_questionnaire(questionnaire, evaluation)
    answers_md = render_answers_md(answers, questionnaire)
    oscal = export_oscal(evaluation, framework)

    center = build_center_data({
        "control-evaluation.json": evaluation,
        "trust-score.json": score,
        "framework-map.json": framework,
        "gap-analysis.json": gaps,
        "governance-inventory.json": inventory,
    })
    center_html = render_center_html(center)

    proof = build_proof({
        "evidence-index.json": index,
        "evidence-freshness.json": freshness,
        "governance-inventory.json": inventory,
        "control-evaluation.json": evaluation,
        "framework-map.json": framework,
        "trust-score.json": score,
        "gap-analysis.json": gaps,
        "questionnaire-answers.md": answers_md,
        "trust-center.html": center_html,
        "trust-oscal.json": oscal,
    })

    report = build_report_data({
        "evidence-index.json": index,
        "governance-inventory.json": inventory,
        "control-evaluation.json": evaluation,
        "framework-map.json": framework,
        "evidence-freshness.json": freshness,
        "trust-score.json": score,
        "gap-analysis.json": gaps,
        "questionnaire-answers-json": answers,
        "trust-proof.json": proof.to_dict(),
    })

    return {
        "scenario": scenario,
        "evidence_index": index,
        "freshness": freshness,
        "inventory": inventory,
        "coverage": coverage,
        "evaluation": evaluation,
        "framework_map": framework,
        "score": score,
        "gaps": gaps,
        "roadmap": roadmap,
        "questionnaire": questionnaire,
        "answers": answers,
        "answers_md": answers_md,
        "oscal": oscal,
        "center": center,
        "center_html": center_html,
        "report": report,
        "proof": proof.to_dict(),
        "proof_valid": verify_proof(proof),
        "expected_score_bucket": _EXPECTED_SCORE[scenario],
    }


def demo_score_bucket(fixture: dict[str, object]) -> str:
    return str(cast("dict[str, object]", fixture["score"]).get("overall_bucket"))
