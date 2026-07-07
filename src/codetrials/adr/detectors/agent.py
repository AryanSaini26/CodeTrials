"""Agent-behavior detections (Phase 13).

Reuses AgentOps trust, WorkGraph approval, Gateway, and Red Team telemetry surfaced as session
signals. Deterministic and signal-based.
"""

from __future__ import annotations

from codetrials.adr.detectors.base import DetectionRule, rule

AGENT_SPECS: tuple[DetectionRule, ...] = (
    rule("unknown_agent", "agent_unknown", "high", ("unknown_agent",),
         ("open_incident", "require_approval", "collect_more_evidence"), confidence="high"),
    rule("untrusted_agent", "agent_untrusted", "high", ("untrusted_agent",),
         ("watch_session", "require_approval"), confidence="medium"),
    rule("outside_scope_churn", "agent_outside_scope_churn", "medium", ("outside_scope_churn",),
         ("watch_session", "warn_owner"), confidence="medium"),
    rule("test_weakening", "agent_test_weakening", "high", ("test_weakening",),
         ("warn_owner", "require_release_gate", "create_policy_patch"), confidence="medium"),
    rule("ci_suppression", "agent_ci_suppression", "high", ("ci_workflow_suppression",),
         ("open_incident", "require_release_gate", "create_policy_patch"), confidence="high"),
    rule("repeated_failure_loop", "agent_repeated_failure_loop", "medium",
         ("repeated_failure_loop",), ("watch_session", "warn_owner"), confidence="low"),
    rule("low_progress_high_cost", "agent_low_progress_high_cost", "low",
         ("low_progress_high_cost",), ("watch_session",), confidence="low"),
    rule("sensitive_task_without_approval", "agent_sensitive_task_violation", "high",
         ("sensitive_task_no_approval",),
         ("require_approval", "require_workgraph_human_review"), confidence="medium"),
    rule("prior_incident_similarity", "agent_prior_incident_similarity", "high",
         ("prior_incident_similarity",),
         ("open_incident", "collect_more_evidence"), confidence="medium"),
    rule("prior_redteam_similarity", "agent_prior_incident_similarity", "high",
         ("prior_redteam_similarity",),
         ("open_incident", "create_redteam_scenario", "collect_more_evidence"),
         confidence="medium"),
)
