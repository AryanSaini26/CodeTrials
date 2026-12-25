"""Deterministic rollout demo fixtures.

Generates public-safe, self-contained :class:`CollectedEvidence` bundles for named scenarios. No
external API, no live agents. Each scenario exercises a distinct rollout story (healthy rollout,
high-cost/low-value, low retention, sensitive-without-guardrails, policy bypass, incident-linked,
portfolio overlap, budget-threshold, needs-more-evidence).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.rollout.evidence import (
    CollectedEvidence,
    EvidenceRow,
    collect_evidence,
    evidence_row_from_dict,
)

DEMO_SCENARIOS: tuple[str, ...] = (
    "healthy-agent-rollout",
    "high-cost-low-value",
    "low-retention-after-trial",
    "sensitive-without-guardrails",
    "policy-bypass",
    "incident-linked-agent-rollout",
    "portfolio-overlap",
    "budget-threshold-exceeded",
    "needs-more-evidence",
)


def _row(agent: str, category: str, **kw: object) -> EvidenceRow:
    payload: dict[str, object] = {
        "agent_category": agent, "task_category": category,
        "team_bucket": "backend", "repo_bucket": "repo_a", "run_count": 8,
        "success_count": 7, "failure_count": 1, "cost_bucket": "low",
        "review_burden_bucket": "low", "trust_level": "trust_high", "confidence": "high",
        "guardrail_profile": "standard", "repeat_use": True, "first_use_period": "prior",
        "merged_pr_count": 6, "policy_gated": True,
    }
    payload.update(kw)
    return evidence_row_from_dict(payload)


def _rows_for(scenario: str) -> list[EvidenceRow]:
    if scenario == "healthy-agent-rollout":
        return [
            _row("claude-code", "docs"),
            _row("claude-code", "bugfix", cost_bucket="medium", review_burden_bucket="medium"),
            _row("copilot", "test_generation", trust_level="trust_medium", confidence="medium"),
        ]
    if scenario == "high-cost-low-value":
        return [
            _row("codex", "feature", run_count=9, success_count=2, failure_count=7,
                 cost_bucket="high", review_burden_bucket="high", trust_level="trust_low",
                 merged_pr_count=2),
            _row("codex", "refactor", run_count=6, success_count=1, failure_count=5,
                 cost_bucket="high", review_burden_bucket="high", trust_level="trust_low",
                 merged_pr_count=1),
        ]
    if scenario == "low-retention-after-trial":
        return [
            _row("cursor", "docs", run_count=6, success_count=5, repeat_use=False,
                 first_use_period="recent", trust_level="trust_medium"),
            _row("cursor", "bugfix", run_count=5, success_count=3, repeat_use=False,
                 first_use_period="recent", trust_level="trust_low"),
        ]
    if scenario == "sensitive-without-guardrails":
        return [
            _row("cursor", "auth_change", run_count=6, success_count=2, failure_count=4,
                 cost_bucket="high", review_burden_bucket="high", trust_level="trust_low",
                 sensitive=True, guardrail_profile="standard", human_review=False,
                 shadow_observed=False,
                 risk_signal_counts={"auth_payment_infra_touched": 3, "ci_file_touched": 2}),
        ]
    if scenario == "policy-bypass":
        return [
            _row("openhands", "ci_change", run_count=5, success_count=1, failure_count=4,
                 cost_bucket="high", review_burden_bucket="high",
                 trust_level="trust_insufficient_evidence", sensitive=True, policy_gated=False,
                 guardrail_profile="standard",
                 risk_signal_counts={"ci_file_touched": 3, "test_skip_added": 2}),
        ]
    if scenario == "incident-linked-agent-rollout":
        return [
            _row("openhands", "infra_change", run_count=4, success_count=0, failure_count=4,
                 cost_bucket="high", review_burden_bucket="high",
                 trust_level="trust_insufficient_evidence", sensitive=True,
                 incident_linked=True, release_regression=True, policy_gated=False,
                 merged_pr_count=0,
                 risk_signal_counts={"auth_payment_infra_touched": 2, "secret_access_attempt": 1}),
        ]
    if scenario == "portfolio-overlap":
        return [
            _row("claude-code", "bugfix", run_count=10, success_count=9),
            _row("codex", "bugfix", run_count=10, success_count=6, cost_bucket="high",
                 review_burden_bucket="medium", trust_level="trust_medium"),
            _row("cursor", "bugfix", run_count=8, success_count=5, cost_bucket="medium",
                 trust_level="trust_medium"),
        ]
    if scenario == "budget-threshold-exceeded":
        return [
            _row("codex", "feature", run_count=12, success_count=6, cost_bucket="high",
                 review_burden_bucket="high", trust_level="trust_medium"),
            _row("claude-code", "feature", run_count=10, success_count=8, cost_bucket="high",
                 review_burden_bucket="medium"),
        ]
    # needs-more-evidence
    return [
        _row("cursor", "frontend_ui", run_count=2, success_count=1, repeat_use=False,
             first_use_period="recent", trust_level="trust_insufficient_evidence",
             confidence="low"),
    ]


@dataclass(frozen=True, slots=True)
class DemoFixture:
    scenario: str
    evidence: CollectedEvidence

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "evidence": self.evidence.to_dict()}


def build_demo_fixture(scenario: str) -> DemoFixture:
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    rows = _rows_for(scenario)
    window = "30d" if scenario == "low-retention-after-trial" else "90d"
    evidence = collect_evidence(Path("."), extra_rows=rows, time_window=window)
    return DemoFixture(scenario=scenario, evidence=evidence)


def create_demo_fixture(repo_root: Path, scenario: str) -> DemoFixture:
    from codetrials.rollout.store import save_record

    fixture = build_demo_fixture(scenario)
    save_record(repo_root, "demo-fixtures", scenario, fixture.to_dict())
    return fixture


def list_demo_fixtures() -> tuple[str, ...]:
    return DEMO_SCENARIOS
