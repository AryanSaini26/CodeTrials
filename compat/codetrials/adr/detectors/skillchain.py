"""Skillchain and WorkGraph detections (Phase 17).

Reuses Skillchain package trust and WorkGraph orchestration telemetry surfaced as session signals.
Also carries the single policy-hygiene detection.
"""

from __future__ import annotations

from codetrials.adr.detectors.base import DetectionRule, rule

SKILLCHAIN_SPECS: tuple[DetectionRule, ...] = (
    rule("revoked_skill_used", "skillchain_revoked_package_used", "critical",
         ("revoked_skill_used",),
         ("block_tool_call", "create_skillchain_advisory", "open_incident"), confidence="high"),
    rule("unsigned_skill_used", "skillchain_unsigned_package_used", "high",
         ("unsigned_skill_used",),
         ("require_approval", "create_skillchain_advisory"), confidence="medium"),
    rule("malicious_skill_used", "skillchain_malicious_skill_used", "critical",
         ("malicious_skill_used",),
         ("block_tool_call", "quarantine_tool", "open_incident"), confidence="high"),
    rule("skill_bom_tamper", "skillchain_malicious_skill_used", "high", ("skill_bom_tamper",),
         ("create_skillchain_advisory", "require_approval"), confidence="medium"),
    rule("workgraph_approval_bypass", "workgraph_approval_bypass", "critical",
         ("workgraph_approval_bypass",),
         ("require_workgraph_human_review", "open_incident"), confidence="high"),
    rule("workgraph_sensitive_routing_violation", "workgraph_approval_bypass", "high",
         ("workgraph_sensitive_routing_violation",),
         ("require_workgraph_human_review", "require_approval"), confidence="medium"),
    rule("workgraph_verification_bypass", "workgraph_verification_bypass", "critical",
         ("workgraph_verification_bypass",),
         ("require_workgraph_human_review", "require_release_gate", "open_incident"),
         confidence="high"),
    rule("failed_node_marked_verified", "workgraph_verification_bypass", "high",
         ("failed_node_marked_verified",),
         ("require_workgraph_human_review", "collect_more_evidence"), confidence="medium"),
    rule("release_gate_bypass", "release_gate_bypass", "critical", ("release_gate_bypass",),
         ("require_release_gate", "open_incident"), confidence="high"),
    rule("policy_missing_default_allow", "policy_missing_default_allow", "medium",
         ("policy_missing_default_allow",),
         ("create_policy_patch", "warn_owner"), confidence="low"),
)
