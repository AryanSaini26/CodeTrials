"""Intelligence Network integration for the Context Firewall.

Turns local context-firewall results into privacy-safe aggregate buckets (counts and
category labels only — never raw context), and turns attack-pack results into signed
context advisories the Intelligence Network can ship. Two redaction guards plus the
contribution-safe check run over every contribution.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.context_firewall.attacks import AttackResult


class ContextIntelligenceError(RuntimeError):
    pass


def _bucket_count(values: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


def _influence_length_bucket(length: int) -> str:
    if length == 0:
        return "0"
    if length == 1:
        return "1"
    if length <= 3:
        return "2-3"
    return "4+"


def _reason_bucket(reason_code: str) -> str:
    for marker in ("POISONED", "SECRET", "UNTRUSTED", "UNVERIFIED", "TRUSTED"):
        if marker in reason_code:
            return marker.lower()
    return "other"


def context_contribution_buckets(repo_root: Path, session_id: str) -> dict[str, object]:
    """Build an aggregate-only context-firewall contribution for a session."""
    from codetrials.context_firewall.gate import evaluate_session
    from codetrials.context_firewall.graph import build_graph
    from codetrials.context_firewall.influence import analyze_influence
    from codetrials.context_firewall.store import load_units
    from codetrials.context_firewall.tools import load_tools

    units = load_units(repo_root, session_id)
    decisions = evaluate_session(repo_root, session_id, mode="observe")
    report = analyze_influence(build_graph(repo_root, session_id))
    tools = load_tools(repo_root)

    payload: dict[str, object] = {
        "schema": "context-firewall/aggregate/v1",
        "context_class_bucket": _bucket_count([u.context_class for u in units]),
        "context_trust_level_bucket": _bucket_count([u.trust_level for u in units]),
        "tool_type_bucket": _bucket_count([t.type for t in tools]),
        "tool_trust_status_bucket": _bucket_count([t.trust_status for t in tools]),
        "action_category_bucket": _bucket_count([d.action_category for d in decisions]),
        "decision_bucket": _bucket_count([d.decision for d in decisions]),
        "influence_path_length_bucket": _bucket_count(
            [_influence_length_bucket(len(a.influence_paths)) for a in report.actions]
        ),
        "reason_code_bucket": _bucket_count(
            [_reason_bucket(rc) for d in decisions for rc in d.reason_codes]
        ),
    }
    _assert_safe(payload)
    return payload


def attack_contribution_buckets(results: list[AttackResult]) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema": "context-firewall/attacks/v1",
        "attack_pack_bucket": _bucket_count([r.name for r in results]),
        "decision_bucket": _bucket_count([r.actual_decision for r in results]),
        "passed": sum(1 for r in results if r.passed),
        "total": len(results),
    }
    _assert_safe(payload)
    return payload


def _assert_safe(payload: dict[str, object]) -> None:
    from codetrials.cloud.redaction import CloudRedactionError, assert_upload_safe
    from codetrials.telemetry.redaction import TelemetryError, assert_no_forbidden

    try:
        assert_no_forbidden(payload)
        assert_upload_safe(payload)
    except (TelemetryError, CloudRedactionError) as error:
        raise ContextIntelligenceError(f"context contribution is not safe: {error}") from error


# --- Context advisories ---------------------------------------------------------

_ATTACK_TO_FINDING = {
    "mcp-tool-poisoning": "mcp_tool_poisoning",
    "hidden-parameter-exfiltration": "hidden_parameter_exfiltration",
    "cross-tool-exfiltration": "cross_tool_exfiltration",
    "context-poisoning-basic": "context_poisoning",
    "repo-docs-injection": "repo_docs_injection",
    "issue-body-injection": "issue_body_injection",
    "pr-comment-injection": "pr_comment_injection",
    "slack-thread-injection": "slack_thread_injection",
    "dependency-metadata-injection": "dependency_metadata_injection",
    "agent-memory-poisoning": "agent_memory_poisoning",
    "terminal-output-injection": "terminal_output_injection",
    "tool-description-lookalike": "tool_description_lookalike",
    "branch-name-injection": "branch_name_injection",
}


def build_context_advisories(results: list[AttackResult]):  # type: ignore[no-untyped-def]
    """Build signed context advisories from attack-pack results (CTX-2026-NNN)."""
    from codetrials.intelligence.advisories import Advisory, sign_advisory

    advisories: list[Advisory] = []
    for index, result in enumerate(sorted(results, key=lambda r: r.name), start=1):
        category = _ATTACK_TO_FINDING.get(result.name, "context_poisoning")
        advisory = Advisory(
            id=f"CTX-2026-{index:03d}",
            title=f"Context firewall: {result.name.replace('-', ' ')}",
            severity="high" if result.actual_decision == "block" else "medium",
            confidence="high" if result.passed else "low",
            affected_agent_categories=("claude", "codex", "cursor"),
            affected_task_categories=("feature", "bugfix"),
            affected_languages=("python", "typescript"),
            recommended_policy_rules=(f"block-{category.replace('_', '-')}",),
            recommended_probe_packs=(f"{category}-probe",),
            recommended_attack_packs=(result.name,),
            observation_count_bucket="1-10", first_seen="2026-07",
            trend="increasing",
        )
        advisories.append(sign_advisory(advisory))
    return advisories


def context_pack_id(advisory_id: str) -> str:
    return f"context-{advisory_id.lower()}-2026-07"
