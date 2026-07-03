"""AgentOps report generator.

Renders one polished, public-safe report (HTML or Markdown) that makes the AgentOps decision
understandable: leaderboard, task-type trust matrix, routing policy, routing decision, shadow-mode
result, early-warning signals, interventions, cost/latency/risk summaries, recommended next steps,
limitations, and proof verification. Inputs are the public-safe artifacts already produced by the
pipeline; nothing private is read.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from typing import cast

from codetrials.agentops.proof import proof_from_dict, verify_agentops_proof

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "agent_leaderboard",
    "task_type_matrix",
    "trust_profiles",
    "routing_policy_summary",
    "routing_decision",
    "shadow_mode_results",
    "early_warning_results",
    "interventions",
    "cost_latency_summary",
    "risk_summary",
    "recommended_next_steps",
    "limitations",
    "proof_verification",
)

_TRUST_RANK = {"trust_high": 3, "trust_medium": 2, "trust_low": 1, "trust_insufficient_evidence": 0}


def _empty_metrics() -> dict[str, object]:
    return {}


@dataclass(frozen=True, slots=True)
class ReportContext:
    trust_model: dict[str, object] | None = None
    routing_decision: dict[str, object] | None = None
    shadow_decision: dict[str, object] | None = None
    monitor_result: dict[str, object] | None = None
    intervention: dict[str, object] | None = None
    proof: dict[str, object] | None = None
    benchmark_results: dict[str, object] | None = None
    metrics: dict[str, object] = field(default_factory=_empty_metrics)


def _profiles(ctx: ReportContext) -> list[dict[str, object]]:
    model = ctx.trust_model or {}
    return cast("list[dict[str, object]]", model.get("agent_profiles", []))


def _leaderboard(ctx: ReportContext) -> list[tuple[str, float, int]]:
    scores: dict[str, list[int]] = {}
    for profile in _profiles(ctx):
        agent = str(profile.get("agent_id", ""))
        scores.setdefault(agent, []).append(_TRUST_RANK.get(str(profile.get("trust_level")), 0))
    ranked = [
        (agent, sum(vals) / len(vals) if vals else 0.0, len(vals))
        for agent, vals in scores.items()
    ]
    ranked.sort(key=lambda row: row[1], reverse=True)
    return ranked


def _proof_status(ctx: ReportContext) -> str:
    if ctx.proof is None:
        return "no proof generated"
    try:
        return "VALID" if verify_agentops_proof(proof_from_dict(ctx.proof)) else "INVALID"
    except Exception:  # pragma: no cover - defensive
        return "unverifiable"


def _executive_summary(ctx: ReportContext) -> str:
    decision = str((ctx.monitor_result or ctx.routing_decision or {}).get("decision", "n/a"))
    leaderboard = _leaderboard(ctx)
    top = leaderboard[0][0] if leaderboard else "(insufficient evidence)"
    return (
        f"AgentOps evaluated {len(_profiles(ctx))} agent/task-category trust profiles. "
        f"Top local agent: {top}. Latest decision: {decision}. "
        f"Proof: {_proof_status(ctx)}."
    )


def _next_steps(ctx: ReportContext) -> list[str]:
    steps = [
        "Review early-warning signals before merging any flagged run.",
        "Adopt the compiled routing policy for repeatable agent selection.",
        "Re-run sensitive tasks under their required guardrail profiles.",
    ]
    if _proof_status(ctx) != "VALID" and ctx.proof is not None:
        steps.append("Regenerate the AgentOps proof; the current one does not verify.")
    return steps


_LIMITATIONS = (
    "Trust is local and evidence-bounded; it is not a global ranking of agents.",
    "Fixture and synthetic data are used for demos; production metrics are not fabricated.",
    "AgentOps recommends actions and packages handoffs; it does not auto-run agents, "
    "auto-merge PRs, or auto-roll back production.",
    "Routing confidence is only reported when there is enough local evidence.",
)


def build_report_markdown(ctx: ReportContext) -> str:
    lines: list[str] = ["# CodeTrials AgentOps report", "", "## Executive summary", "",
                        _executive_summary(ctx), "", "## Agent leaderboard", ""]
    leaderboard = _leaderboard(ctx)
    if leaderboard:
        lines.append("| Agent | Avg trust score | Profiles |")
        lines.append("| --- | --- | --- |")
        for agent, score, count in leaderboard:
            lines.append(f"| {agent} | {score:.2f} | {count} |")
    else:
        lines.append("_Insufficient evidence for a leaderboard._")

    lines += ["", "## Task-type trust matrix", ""]
    profiles = _profiles(ctx)
    if profiles:
        lines.append("| Agent | Category | Trust | Confidence | Guardrail |")
        lines.append("| --- | --- | --- | --- | --- |")
        for p in profiles:
            lines.append(
                f"| {p.get('agent_id')} | {p.get('task_category')} | {p.get('trust_level')} | "
                f"{p.get('confidence')} | {p.get('recommended_guardrail_profile')} |")
    else:
        lines.append("_No trust profiles available._")

    rd = ctx.routing_decision or {}
    lines += ["", "## Routing decision", "",
              f"- Decision: {rd.get('decision', 'n/a')}",
              f"- Preferred agent: {rd.get('preferred_agent', 'n/a')}",
              f"- Fallback agent: {rd.get('fallback_agent', 'n/a')}",
              f"- Confidence: {rd.get('confidence', 'n/a')}"]

    sd = ctx.shadow_decision or {}
    lines += ["", "## Shadow-mode result", "",
              f"- Observed agent: {sd.get('observed_agent', 'n/a')}",
              f"- Recommended agent: {sd.get('recommended_agent', 'n/a')}",
              f"- Match: {sd.get('decision_match', 'n/a')}",
              f"- Expected risk delta: {sd.get('expected_risk_delta', 'n/a')}"]

    mr = ctx.monitor_result or {}
    signals = ", ".join(str(s) for s in cast("list[object]", mr.get("signals", []))) or "none"
    lines += ["", "## Early-warning results", "",
              f"- Decision: {mr.get('decision', 'n/a')}",
              f"- Signals: {signals}",
              f"- Confidence: {mr.get('confidence', 'n/a')}"]

    iv = ctx.intervention or {}
    lines += ["", "## Interventions", "",
              f"- Action: {iv.get('action', 'n/a')}",
              f"- Requires confirmation: {iv.get('requires_confirmation', 'n/a')}"]

    lines += ["", "## Recommended next steps", ""]
    lines += [f"{i}. {step}" for i, step in enumerate(_next_steps(ctx), start=1)]

    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in _LIMITATIONS]

    lines += ["", "## Proof verification", "", f"- Status: {_proof_status(ctx)}",
              f"- Proof id: {(ctx.proof or {}).get('proof_id', 'n/a')}", ""]
    lines.append("Public-safe report generated from local artifacts. No production data.")
    return "\n".join(lines) + "\n"


def build_report_html(ctx: ReportContext) -> str:
    def esc(value: object) -> str:
        return html.escape(str(value))

    rows = "".join(
        f"<tr><td>{esc(a)}</td><td>{score:.2f}</td><td>{count}</td></tr>"
        for a, score, count in _leaderboard(ctx)
    ) or "<tr><td colspan='3'>Insufficient evidence</td></tr>"
    matrix = "".join(
        f"<tr><td>{esc(p.get('agent_id'))}</td><td>{esc(p.get('task_category'))}</td>"
        f"<td>{esc(p.get('trust_level'))}</td><td>{esc(p.get('confidence'))}</td>"
        f"<td>{esc(p.get('recommended_guardrail_profile'))}</td></tr>"
        for p in _profiles(ctx)
    ) or "<tr><td colspan='5'>No profiles</td></tr>"
    limitations = "".join(f"<li>{esc(item)}</li>" for item in _LIMITATIONS)
    steps = "".join(f"<li>{esc(step)}</li>" for step in _next_steps(ctx))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AgentOps report</title></head><body>"
        "<h1>CodeTrials AgentOps report</h1>"
        f"<h2>Executive summary</h2><p>{esc(_executive_summary(ctx))}</p>"
        "<h2>Agent leaderboard</h2>"
        "<table border='1' cellpadding='6'><tr><th>Agent</th><th>Avg trust score</th>"
        f"<th>Profiles</th></tr>{rows}</table>"
        "<h2>Task-type trust matrix</h2>"
        "<table border='1' cellpadding='6'><tr><th>Agent</th><th>Category</th><th>Trust</th>"
        f"<th>Confidence</th><th>Guardrail</th></tr>{matrix}</table>"
        f"<h2>Recommended next steps</h2><ol>{steps}</ol>"
        f"<h2>Limitations</h2><ul>{limitations}</ul>"
        f"<h2>Proof verification</h2><p>Status: <strong>{esc(_proof_status(ctx))}</strong></p>"
        "<p><em>Public-safe report generated from local artifacts. No production data.</em></p>"
        "</body></html>\n"
    )
