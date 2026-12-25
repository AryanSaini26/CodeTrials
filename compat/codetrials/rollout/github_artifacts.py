"""GitHub-native rollout artifacts.

Renders public-safe issue comments, PR comments, and check payloads from rollout artifacts. Buckets,
decisions, and reason codes only — never source, diffs, names, repo names, or PR text.
"""

from __future__ import annotations

from typing import cast

from codetrials.rollout.pipeline import RolloutArtifacts
from codetrials.rollout.proof import RolloutProof, verify_rollout_proof

COMMENT_MARKER = "<!-- codetrials-rollout-intelligence-comment:v1 -->"

_DECISION_LABEL: dict[str, str] = {
    "expand_agent": "EXPAND AGENT",
    "restrict_agent": "RESTRICT AGENT",
    "keep_agent_limited": "KEEP LIMITED",
    "pause_agent_rollout": "PAUSE ROLLOUT",
    "needs_more_evidence": "NEEDS MORE EVIDENCE",
    "require_strict_guardrails": "REQUIRE STRICT GUARDRAILS",
    "require_human_review": "REQUIRE HUMAN REVIEW",
}


def _headline_decision(artifacts: RolloutArtifacts) -> str:
    risk = str(artifacts.risk.get("overall_risk_bucket", "unknown"))
    if artifacts.policy_compliance.get("bypass_events"):
        return "pause_agent_rollout"
    if risk in {"high", "critical"} or artifacts.policy_compliance.get("missing_guardrail_events"):
        return "require_strict_guardrails"
    if artifacts.budget.get("exceeded"):
        return "require_budget_approval"
    portfolio = cast("list[dict[str, object]]",
                     artifacts.portfolio.get("recommendations", []))
    for rec in portfolio:
        if rec.get("decision") == "expand_agent":
            return "expand_agent"
    return "needs_more_evidence"


def _why(artifacts: RolloutArtifacts) -> list[str]:
    reasons: list[str] = []
    risk = artifacts.risk.get("overall_risk_bucket")
    reasons.append(f"AI-agent rollout risk is {risk}.")
    reasons.append(f"Estimated cost is {artifacts.cost.get('overall_cost_bucket')} "
                   f"(budget exceeded: {artifacts.budget.get('exceeded')}).")
    reasons.append(f"Review burden is {artifacts.review_burden.get('overall_burden_bucket')}.")
    reasons.append(f"Local evidence confidence is {artifacts.recommendations.get('confidence')}.")
    return reasons


def _next_steps(artifacts: RolloutArtifacts) -> list[str]:
    steps = ["Keep sensitive task categories in shadow mode or human review.",
             "Require PR Firewall and Release Assurance for release-sensitive work."]
    if artifacts.budget.get("exceeded"):
        steps.append("Require budget approval before expanding the highest-cost agents.")
    steps.append("Collect more evidence for 30 days before broadening autonomous rollout.")
    return steps


def render_comment(artifacts: RolloutArtifacts, proof: RolloutProof | None = None) -> str:
    decision = _headline_decision(artifacts)
    label = _DECISION_LABEL.get(decision, decision.upper())
    why = "\n".join(f"- {w}" for w in _why(artifacts))
    steps = "\n".join(f"- {s}" for s in _next_steps(artifacts))
    return (
        f"{COMMENT_MARKER}\n\n"
        "## CodeTrials AgentOps Rollout Intelligence\n\n"
        f"**Decision:** {label}\n\n"
        "**Why**\n"
        f"{why}\n\n"
        "**Recommended next steps**\n"
        f"{steps}\n\n"
        "**Verification**\nRun:\n\n"
        "```bash\ncodetrials rollout proof verify rollout-proof.json\n```\n"
    )


def render_issue_comment(artifacts: RolloutArtifacts, proof: RolloutProof | None = None) -> str:
    return render_comment(artifacts, proof)


def render_check(
    artifacts: RolloutArtifacts, proof: RolloutProof | None = None
) -> dict[str, object]:
    decision = _headline_decision(artifacts)
    conclusion = {
        "expand_agent": "success",
        "needs_more_evidence": "neutral",
        "require_budget_approval": "action_required",
        "require_strict_guardrails": "action_required",
        "require_human_review": "action_required",
        "restrict_agent": "action_required",
        "pause_agent_rollout": "failure",
    }.get(decision, "neutral")
    proof_status = "n/a" if proof is None else (
        "valid" if verify_rollout_proof(proof) else "invalid")
    return {
        "name": "codetrials-rollout-intelligence",
        "conclusion": conclusion,
        "decision": decision,
        "summary": {
            "risk_bucket": artifacts.risk.get("overall_risk_bucket"),
            "cost_bucket": artifacts.cost.get("overall_cost_bucket"),
            "value_bucket": artifacts.value.get("overall_value_bucket"),
            "adoption_stage": artifacts.adoption.get("adoption_stage"),
            "proof": proof_status,
        },
    }
