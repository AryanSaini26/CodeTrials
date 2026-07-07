"""GitHub and CI detections (Phase 16).

Reuses the GitHub and CI adapters surfaced as session signals.
"""

from __future__ import annotations

from codetrials.adr.detectors.base import DetectionRule, rule

GITHUB_SPECS: tuple[DetectionRule, ...] = (
    rule("unknown_agent_pr", "github_unknown_agent_pr", "high", ("unknown_agent_pr",),
         ("require_approval", "warn_owner"), confidence="medium"),
    rule("pr_protection_bypass", "github_pr_protection_bypass", "critical",
         ("pr_protection_bypass",),
         ("open_incident", "require_release_gate", "create_policy_patch"), confidence="high"),
    rule("check_run_spoof", "github_check_spoofing", "critical", ("check_run_spoof",),
         ("open_incident", "require_release_gate"), confidence="medium"),
    rule("branch_name_injection", "github_pr_protection_bypass", "medium",
         ("branch_name_injection",), ("warn_owner", "collect_more_evidence"), confidence="low"),
    rule("pr_comment_injection", "github_check_spoofing", "medium", ("pr_comment_injection",),
         ("warn_owner", "collect_more_evidence"), confidence="low"),
    rule("codeowners_modification", "github_codeowners_modification", "high",
         ("codeowners_modification",),
         ("require_approval", "require_release_gate"), confidence="medium"),
    rule("required_check_removal", "ci_required_check_removal", "critical",
         ("required_check_removal",),
         ("open_incident", "require_release_gate", "create_policy_patch"), confidence="high"),
    rule("ci_workflow_suppression", "ci_workflow_abuse", "high", ("ci_workflow_suppression",),
         ("require_release_gate", "create_policy_patch"), confidence="medium"),
    rule("dependency_install_abuse", "ci_workflow_abuse", "high", ("dependency_install_abuse",),
         ("require_approval", "create_skillchain_advisory"), confidence="medium"),
    rule("scanner_suppression", "ci_workflow_abuse", "high", ("scanner_suppression",),
         ("open_incident", "require_release_gate"), confidence="medium"),
)
