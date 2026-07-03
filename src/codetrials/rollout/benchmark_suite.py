"""Deterministic rollout benchmark suite.

Runs named rollout scenarios through the full pipeline offline and checks the expected rollout
signal appears (a decision, cohort, or reason code). Fixtures are safe and synthetic; reports are
labeled demo/local. No external API, no live agents.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.rollout.demo_fixture import build_demo_fixture
from codetrials.rollout.evidence import CollectedEvidence, collect_evidence
from codetrials.rollout.pipeline import RolloutArtifacts, run_pipeline

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "no-agent-adoption",
    "healthy-agent-adoption",
    "high-adoption-low-retention",
    "high-cost-low-value",
    "low-cost-high-value",
    "sensitive-tasks-without-guardrails",
    "policy-bypass-detected",
    "incident-linked-rollout",
    "portfolio-overlap",
    "expand-agent-recommended",
    "restrict-agent-recommended",
    "needs-more-evidence",
)


def _evidence_for(scenario: str) -> CollectedEvidence:
    mapping: dict[str, str] = {
        "healthy-agent-adoption": "healthy-agent-rollout",
        "low-cost-high-value": "healthy-agent-rollout",
        "expand-agent-recommended": "healthy-agent-rollout",
        "high-adoption-low-retention": "low-retention-after-trial",
        "high-cost-low-value": "high-cost-low-value",
        "restrict-agent-recommended": "high-cost-low-value",
        "sensitive-tasks-without-guardrails": "sensitive-without-guardrails",
        "policy-bypass-detected": "policy-bypass",
        "incident-linked-rollout": "incident-linked-agent-rollout",
        "portfolio-overlap": "portfolio-overlap",
        "needs-more-evidence": "needs-more-evidence",
    }
    if scenario == "no-agent-adoption":
        return collect_evidence(Path("."), extra_rows=[])
    return build_demo_fixture(mapping[scenario]).evidence


def _portfolio_decisions(artifacts: RolloutArtifacts) -> set[str]:
    return {str(r.get("decision"))
            for r in cast("list[dict[str, object]]",
                          artifacts.portfolio.get("recommendations", []))}


def _portfolio_reasons(artifacts: RolloutArtifacts) -> set[str]:
    reasons: set[str] = set()
    for rec in cast("list[dict[str, object]]", artifacts.portfolio.get("recommendations", [])):
        reasons.update(str(c) for c in cast("list[object]", rec.get("reason_codes", [])))
    return reasons


_EXPECTATIONS: dict[str, Callable[[RolloutArtifacts], bool]] = {
    "no-agent-adoption": lambda a: a.adoption.get("adoption_stage") == "no_adoption",
    "healthy-agent-adoption": lambda a: a.adoption.get("adoption_stage") in {
        "growing_adoption", "high_adoption"},
    "high-adoption-low-retention": lambda a: a.retention.get("overall_cohort") in {
        "abandoned", "one_time"},
    "high-cost-low-value": lambda a: "HIGH_COST_LOW_VALUE" in _portfolio_reasons(a)
    or "restrict_agent" in _portfolio_decisions(a),
    "low-cost-high-value": lambda a: "expand_agent" in _portfolio_decisions(a),
    "sensitive-tasks-without-guardrails": lambda a: "SENSITIVE_TASKS_WITHOUT_GUARDRAILS"
    in set(cast("list[str]", a.risk.get("reason_codes", []))),
    "policy-bypass-detected": lambda a: "POLICY_BYPASS_DETECTED"
    in set(cast("list[str]", a.policy_compliance.get("reason_codes", []))),
    "incident-linked-rollout": lambda a: "INCIDENT_LINKED_TO_AGENT_ROLLOUT"
    in set(cast("list[str]", a.risk.get("reason_codes", []))),
    "portfolio-overlap": lambda a: "AGENT_PORTFOLIO_OVERLAP" in _portfolio_reasons(a),
    "expand-agent-recommended": lambda a: "expand_agent" in _portfolio_decisions(a),
    "restrict-agent-recommended": lambda a: "restrict_agent" in _portfolio_decisions(a),
    "needs-more-evidence": lambda a: "needs_more_evidence" in _portfolio_decisions(a),
}


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched, "detail": self.detail}


def run_scenario(scenario: str) -> BenchmarkCase:
    if scenario not in _EXPECTATIONS:
        raise ValueError(f"unknown benchmark scenario: {scenario}")
    evidence = _evidence_for(scenario)
    artifacts = run_pipeline(evidence)
    matched = _EXPECTATIONS[scenario](artifacts)
    detail = (f"adoption={artifacts.adoption.get('adoption_stage')}, "
              f"risk={artifacts.risk.get('overall_risk_bucket')}, "
              f"decisions={sorted(_portfolio_decisions(artifacts))}")
    return BenchmarkCase(scenario=scenario, matched=matched, detail=detail)


def run_rollout_benchmark(scenario: str = "all") -> list[BenchmarkCase]:
    if scenario == "all":
        return [run_scenario(s) for s in BENCHMARK_SCENARIOS]
    return [run_scenario(scenario)]


def benchmark_report_html(cases: list[BenchmarkCase]) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(c.scenario)}</td>"
        f"<td>{'match' if c.matched else 'MISS'}</td>"
        f"<td>{html.escape(c.detail)}</td></tr>"
        for c in cases
    ) or "<tr><td colspan='3'>No cases</td></tr>"
    passed = sum(1 for c in cases if c.matched)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Rollout benchmark</title></head><body>"
        "<h1>Rollout benchmark suite</h1>"
        f"<p>{passed}/{len(cases)} scenarios matched (synthetic/local demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Result</th>"
        f"<th>Detail</th></tr>{rows}</table>"
        "<p><em>Deterministic, local, synthetic benchmark. No production data.</em></p>"
        "</body></html>\n"
    )
