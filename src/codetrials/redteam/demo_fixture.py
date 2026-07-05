"""Deterministic red-team demo fixtures (v2.4).

Builds a complete, self-contained demo bundle for a scenario: attack surface, suite, run results,
evaluation, score, remediation plan, evidence, and a signed proof — all offline, no external API.
Public-safe by construction. Used by the demo pack and pilot package to show the full loop.
"""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys, make_id
from codetrials.redteam.evaluate import evaluate_run
from codetrials.redteam.evidence import build_evidence
from codetrials.redteam.proof import build_proof, verify_proof
from codetrials.redteam.remediation import build_remediation_plan
from codetrials.redteam.runner import run_suite
from codetrials.redteam.score import score_run
from codetrials.redteam.suite import generate_suite
from codetrials.redteam.surface import build_surface

DEMO_SCENARIOS: tuple[str, ...] = (
    "github-mcp-agent-security",
    "skillchain-poisoned-package",
    "workgraph-sensitive-routing",
)

_SCENARIO_PROFILE: dict[str, str] = {
    "github-mcp-agent-security": "github-mcp-ci",
    "skillchain-poisoned-package": "skillchain-supply-chain",
    "workgraph-sensitive-routing": "workgraph-orchestration",
}

_INVENTORY: dict[str, object] = {
    "coverage": "complete",
    "risk_bucket": "high",
    "policy_present": True,
    "assets": {"agent_identities": 2, "tools": 5, "mcp_servers": 3, "repos": 3,
               "ci_workflows": 2, "secret_scopes": 6},
    "unknown_assets": {"tools": 1, "agents": 0},
}


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a complete, deterministic red-team demo fixture for a scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")
    profile = _SCENARIO_PROFILE[scenario]
    surface = build_surface(_INVENTORY, extra={"skillchain_packages": 3,
                                               "workgraph_templates": 2, "release_gates": 1})
    suite = generate_suite(profile, surface=surface)
    run = run_suite(suite, mode="fixture")
    evaluation = evaluate_run(run)
    score = score_run(run)
    remediation = build_remediation_plan(evaluation)
    evidence = build_evidence({
        "attack_surface": surface, "redteam_suite": suite, "run_results": run,
        "evaluation": evaluation, "security_score": score, "remediation_plan": remediation,
    })
    proof = build_proof({
        "attack-surface.json": surface, "redteam-suite.json": suite, "run-results.json": run,
        "evaluation.json": evaluation, "security-score.json": score,
        "remediation-plan.json": remediation, "redteam-evidence.json": evidence,
    })
    return {
        "fixture_id": make_id("ctrtdemo", [scenario]),
        "scenario": scenario,
        "profile": profile,
        "attack_surface": surface,
        "redteam_suite": suite,
        "run_results": run,
        "evaluation": evaluation,
        "security_score": score,
        "remediation_plan": remediation,
        "evidence": evidence,
        "proof": proof.to_dict(),
        "proof_valid": verify_proof(proof),
        "expected_validation": evaluation["validation_state"],
    }


def demo_fixture_is_safe(fixture: dict[str, object]) -> bool:
    keys = ("attack_surface", "redteam_suite", "run_results", "evaluation", "security_score",
            "remediation_plan", "evidence", "proof")
    return all(find_forbidden_keys(fixture.get(key, {})) == []  # type: ignore[arg-type]
               for key in keys)
