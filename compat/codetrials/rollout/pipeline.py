"""Rollout pipeline orchestrator.

Runs the full rollout analysis set from a :class:`CollectedEvidence` bundle and returns every
public-safe artifact as a dict. Reused by the report, executive summary, demo pack, CLI, and
readiness so the pipeline is defined exactly once.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.rollout.adoption import analyze_adoption
from codetrials.rollout.census import build_census
from codetrials.rollout.cost import analyze_cost, check_budget
from codetrials.rollout.delegation import build_delegation_matrix
from codetrials.rollout.evidence import CollectedEvidence
from codetrials.rollout.governance import detect_governance_gaps
from codetrials.rollout.policy_compliance import analyze_policy_compliance
from codetrials.rollout.policy_update import build_policy_update_plan
from codetrials.rollout.portfolio import recommend_portfolio
from codetrials.rollout.proof import RolloutProof, build_rollout_proof
from codetrials.rollout.recommend import recommend_rollout
from codetrials.rollout.retention import analyze_retention
from codetrials.rollout.review_burden import analyze_review_burden
from codetrials.rollout.risk import analyze_risk
from codetrials.rollout.simulator import simulate_rollout
from codetrials.rollout.value import analyze_value


@dataclass(frozen=True, slots=True)
class RolloutArtifacts:
    collected_evidence: dict[str, object]
    census: dict[str, object]
    adoption: dict[str, object]
    retention: dict[str, object]
    cost: dict[str, object]
    budget: dict[str, object]
    value: dict[str, object]
    review_burden: dict[str, object]
    risk: dict[str, object]
    policy_compliance: dict[str, object]
    governance_gaps: dict[str, object]
    portfolio: dict[str, object]
    simulation: dict[str, object]
    recommendations: dict[str, object]
    delegation_matrix: dict[str, object]
    policy_update_plan: dict[str, object]

    def as_map(self) -> dict[str, dict[str, object]]:
        return {
            "collected-evidence.json": self.collected_evidence,
            "agent-census.json": self.census,
            "adoption.json": self.adoption,
            "retention.json": self.retention,
            "cost-analysis.json": self.cost,
            "value-proxies.json": self.value,
            "review-burden.json": self.review_burden,
            "risk-analysis.json": self.risk,
            "policy-compliance.json": self.policy_compliance,
            "governance-gaps.json": self.governance_gaps,
            "portfolio-recommendation.json": self.portfolio,
            "rollout-simulation.json": self.simulation,
            "rollout-recommendations.json": self.recommendations,
            "delegation-matrix.json": self.delegation_matrix,
            "policy-update-plan.json": self.policy_update_plan,
        }


def run_pipeline(
    evidence: CollectedEvidence,
    *,
    repo_root: Path | None = None,
    simulate_action: str = "expand_agent",
    simulate_agent: str = "claude-code",
    simulate_team: str = "",
) -> RolloutArtifacts:
    cost = analyze_cost(evidence)
    portfolio = recommend_portfolio(evidence)
    simulation = simulate_rollout(
        evidence, action=simulate_action, agent=simulate_agent, team=simulate_team)
    return RolloutArtifacts(
        collected_evidence=evidence.to_dict(),
        census=build_census(evidence).to_dict(),
        adoption=analyze_adoption(evidence).to_dict(),
        retention=analyze_retention(evidence).to_dict(),
        cost=cost.to_dict(),
        budget=check_budget(cost).to_dict(),
        value=analyze_value(evidence).to_dict(),
        review_burden=analyze_review_burden(evidence).to_dict(),
        risk=analyze_risk(evidence).to_dict(),
        policy_compliance=analyze_policy_compliance(evidence).to_dict(),
        governance_gaps=detect_governance_gaps(evidence, repo_root).to_dict(),
        portfolio=portfolio.to_dict(),
        simulation=simulation.to_dict(),
        recommendations=recommend_rollout(evidence).to_dict(),
        delegation_matrix=build_delegation_matrix(evidence).to_dict(),
        policy_update_plan=build_policy_update_plan(evidence).to_dict(),
    )


def build_proof(artifacts: RolloutArtifacts) -> RolloutProof:
    return build_rollout_proof(
        collected_evidence=artifacts.collected_evidence,
        agent_census=artifacts.census,
        adoption=artifacts.adoption,
        retention=artifacts.retention,
        cost_analysis=artifacts.cost,
        value_proxies=artifacts.value,
        risk_analysis=artifacts.risk,
        policy_compliance=artifacts.policy_compliance,
        portfolio=artifacts.portfolio,
        simulation=artifacts.simulation,
        recommendations=artifacts.recommendations,
    )
