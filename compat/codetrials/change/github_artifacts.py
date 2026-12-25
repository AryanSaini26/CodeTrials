"""GitHub-native change assurance artifacts (Phase 11).

Renders a PR comment and a check-run JSON from the change assurance decision. No live external
calls. Public-safe: categories, buckets, hashes, and reason codes only — no code, diffs, paths, or
repo names, and no fake claims.
"""

from __future__ import annotations

from typing import cast

COMMENT_MARKER = "<!-- codetrials-change-assurance -->"

_EMOJI: dict[str, str] = {
    "approve_with_evidence": "✅",
    "require_human_review": "⚠️",
    "block_until_fixed": "❌",
    "insufficient_evidence": "❔",
}

# recommendation -> GitHub check conclusion.
_CONCLUSION: dict[str, str] = {
    "approve_with_evidence": "success",
    "require_human_review": "action_required",
    "block_until_fixed": "failure",
    "insufficient_evidence": "neutral",
}


def build_summary(artifacts: dict[str, object]) -> dict[str, object]:
    """Assemble a public-safe summary for GitHub artifacts from stored change artifacts."""
    policy = cast("dict[str, object]", artifacts.get("change-policy-decision.json") or {})
    scanner = cast("dict[str, object]", artifacts.get("scanner-evidence.json") or {})
    context = cast("dict[str, object]", artifacts.get("agentic-context.json") or {})
    conflicts = cast("dict[str, object]", artifacts.get("coactive-change-risk.json") or {})
    proof = cast("dict[str, object]", artifacts.get("change-assurance-proof.json") or {})
    record = cast("dict[str, object]", artifacts.get("change-record.json") or {})

    recommendation = str(policy.get("recommendation", "insufficient_evidence"))
    dims = cast("dict[str, object]", policy.get("dimensions") or {})
    return {
        "recommendation": recommendation,
        "change_hash": str(record.get("change_hash", "unknown")),
        "pr_hash": str(record.get("pr_hash", "unknown")),
        "agent_category": str(record.get("agent_category", "unknown")),
        "scanner_status": str(scanner.get("overall_status_bucket", "missing")),
        "scanner_severity": str(scanner.get("highest_severity_bucket", "unknown")),
        "mcp_posture": str(context.get("mcp_posture_bucket", "unknown")),
        "gateway_decision": str(dims.get("gateway_decision", "unknown")),
        "adr_detection": str(context.get("adr_detection_bucket", "unknown")),
        "trust_gap": str(context.get("trust_gap_bucket", "unknown")),
        "conflict_risk": str(conflicts.get("overall_conflict_risk_bucket", "low")),
        "proof_status": "present" if proof else "missing",
        "confidence": str(policy.get("confidence_bucket", "low")),
        "blocking_signals": policy.get("blocking_signals", []),
        "review_signals": policy.get("review_signals", []),
        "insufficient_reasons": policy.get("insufficient_reasons", []),
    }


def render_pr_comment(summary: dict[str, object]) -> str:
    recommendation = str(summary.get("recommendation", "insufficient_evidence"))
    emoji = _EMOJI.get(recommendation, "❔")
    why = _why(summary)
    return (
        f"{COMMENT_MARKER}\n"
        f"## {emoji} CodeTrials change assurance: `{recommendation}`\n\n"
        f"**Why.** {why}\n\n"
        "**Evidence summary**\n"
        f"- Scanner evidence: **{summary.get('scanner_status')}** "
        f"(highest severity {summary.get('scanner_severity')})\n"
        f"- Agent / tool / MCP: agent **{summary.get('agent_category')}**, MCP posture "
        f"**{summary.get('mcp_posture')}**, gateway **{summary.get('gateway_decision')}**\n"
        f"- Co-active change risk: **{summary.get('conflict_risk')}**\n"
        f"- Trust / ADR: trust gap **{summary.get('trust_gap')}**, ADR "
        f"**{summary.get('adr_detection')}**\n"
        f"- Proof: **{summary.get('proof_status')}** · confidence "
        f"**{summary.get('confidence')}**\n\n"
        "**Privacy note.** Source-free — no source code, diffs, prompts, logs, paths, repo names, "
        "URLs, or secrets are stored or shown.\n\n"
        "**Limitations.** CodeTrials records external scanner status as evidence; it does not run "
        "or replace scanners, and makes no confirmed-vulnerability or compliance claim. "
        "Data labeled `local_demo`.\n"
    )


def _why(summary: dict[str, object]) -> str:
    recommendation = str(summary.get("recommendation"))
    if recommendation == "approve_with_evidence":
        return "Scanner evidence and agentic context are present; no blocking or review signals."
    if recommendation == "block_until_fixed":
        signals = ", ".join(_as_list(summary.get("blocking_signals"))) or "unknown"
        return f"Blocking signals: {signals}."
    if recommendation == "require_human_review":
        signals = ", ".join(_as_list(summary.get("review_signals"))) or "unknown"
        return f"Review signals: {signals}."
    reasons = ", ".join(_as_list(summary.get("insufficient_reasons"))) or "unknown"
    return f"Insufficient evidence: {reasons}."


def _as_list(value: object) -> list[str]:
    return [str(v) for v in cast("list[object]", value)] if isinstance(value, list) else []


def render_check_run(summary: dict[str, object]) -> dict[str, object]:
    recommendation = str(summary.get("recommendation", "insufficient_evidence"))
    conclusion = _CONCLUSION.get(recommendation, "neutral")
    return {
        "name": "CodeTrials Change Assurance",
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"Change assurance: {recommendation}",
            "summary": (
                f"Scanner {summary.get('scanner_status')} (severity "
                f"{summary.get('scanner_severity')}); MCP {summary.get('mcp_posture')}; "
                f"conflict {summary.get('conflict_risk')}; trust gap {summary.get('trust_gap')}; "
                f"proof {summary.get('proof_status')}. Source-free; local_demo."),
        },
        "recommendation": recommendation,
        "reason_code": (
            "CHANGE_POLICY_BLOCKED" if recommendation == "block_until_fixed" else
            "CHANGE_POLICY_APPROVED" if recommendation == "approve_with_evidence" else
            "CHANGE_POLICY_REVIEW_REQUIRED" if recommendation == "require_human_review" else
            "CHANGE_POLICY_INSUFFICIENT_EVIDENCE"),
    }
