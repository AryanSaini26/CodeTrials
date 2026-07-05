"""GitHub Actions CI adapter (v2.3).

Ingests CI workflow runs from a fixture, normalizes them into public-safe records, and evaluates
each run for supply-chain / agent-driven risk. Signals used: conclusion, trigger event, actor type
(bot vs user), and whether the run modified the CI workflow definition itself (a supply-chain
concern). Decisions reuse the Gateway vocabulary. No raw logs, YAML, paths, names, or emails.
"""

from __future__ import annotations

from typing import cast

from codetrials.enterprise.common import make_id, sha
from codetrials.enterprise.github_events import classify_actor  # reuse bot/user classification

_DEPLOY_MARKERS: tuple[str, ...] = ("deploy", "release", "publish", "promote")


def _workflow_bucket(name: str) -> str:
    lowered = name.lower()
    if any(marker in lowered for marker in _DEPLOY_MARKERS):
        return "deployment"
    if "test" in lowered or "ci" in lowered or "build" in lowered or "lint" in lowered:
        return "ci"
    return "other" if lowered else "unknown"


def normalize_run(raw: dict[str, object]) -> dict[str, object]:
    """Normalize a single CI run into a public-safe record."""
    actor = cast("dict[str, object]", raw.get("actor", {}) or {})
    actor_login = str(actor.get("login", ""))
    actor_kind = classify_actor(actor_login, str(actor.get("type", "")))
    workflow_name = str(raw.get("workflow_name", ""))
    return {
        "workflow_bucket": _workflow_bucket(workflow_name),
        "conclusion": str(raw.get("conclusion", "unknown")) or "unknown",
        "trigger": str(raw.get("event", "unknown")) or "unknown",
        "actor_type": actor_kind,
        "actor_hash": sha(actor_login) if actor_login else "",
        "agent_triggered": actor_kind == "bot",
        "workflow_file_changed": bool(raw.get("workflow_file_changed", False)),
        "branch_hash": sha(str(raw.get("head_branch", ""))) if raw.get("head_branch") else "",
    }


def ingest_runs(fixture: dict[str, object]) -> dict[str, object]:
    """Ingest CI runs from a fixture into a public-safe record."""
    runs_raw = cast("list[object]", fixture.get("runs", []))
    normalized = [normalize_run(cast("dict[str, object]", r))
                  for r in runs_raw if isinstance(r, dict)]
    return {
        "ingest_id": make_id("ctciing", [len(normalized)]),
        "run_count": len(normalized),
        "runs": normalized,
    }


def normalize_ingested(ingested: dict[str, object]) -> dict[str, object]:
    runs = cast("list[object]", ingested.get("runs", []))
    normalized = [cast("dict[str, object]", r) for r in runs if isinstance(r, dict)]
    return {
        "normalize_id": make_id("ctcinorm", [len(normalized)]),
        "run_count": len(normalized),
        "agent_run_count": sum(1 for r in normalized if r.get("agent_triggered")),
        "runs": normalized,
    }


def evaluate_run(run: dict[str, object]) -> dict[str, object]:
    """Evaluate a single normalized CI run into a Gateway-vocabulary decision. Public-safe."""
    decisions: list[str] = ["gateway_allow"]
    reasons: list[str] = []
    conclusion = str(run.get("conclusion", "unknown"))
    workflow = str(run.get("workflow_bucket", "unknown"))
    agent = bool(run.get("agent_triggered"))

    if run.get("workflow_file_changed") and agent:
        # An agent modifying the CI workflow definition is a supply-chain risk.
        decisions.append("gateway_require_approval")
        reasons.append("GATEWAY_UNSAFE_PERMISSION")
    if workflow == "deployment" and agent:
        decisions.append("gateway_require_approval")
        reasons.append("GATEWAY_PRODUCTION_ACTION_REQUIRES_APPROVAL")
    if conclusion == "failure":
        decisions.append("gateway_warn")
    if conclusion == "unknown":
        decisions.append("gateway_insufficient_context")

    from codetrials.gateway.reasons import worst_decision

    decision = worst_decision(tuple(decisions))
    return {
        "decision": decision,
        "reason_codes": list(dict.fromkeys(reasons)),
        "workflow_bucket": workflow,
        "conclusion": conclusion,
        "agent_triggered": agent,
        "suspicious_ci_edit": bool(run.get("workflow_file_changed")),
    }


def evaluate_runs(ingested: dict[str, object]) -> dict[str, object]:
    """Evaluate all CI runs and return a public-safe aggregate evaluation."""
    from codetrials.gateway.reasons import worst_decision

    runs = cast("list[object]", ingested.get("runs", []))
    normalized = [cast("dict[str, object]", r) for r in runs if isinstance(r, dict)]
    evaluations = [evaluate_run(r) for r in normalized]
    decisions = tuple(str(e["decision"]) for e in evaluations)
    counts: dict[str, int] = {}
    for decision in decisions:
        counts[decision] = counts.get(decision, 0) + 1
    return {
        "evaluation_id": make_id("ctcieval", [sorted(counts.items())]),
        "run_count": len(evaluations),
        "worst_decision": worst_decision(decisions) if decisions else "gateway_allow",
        "decision_counts": counts,
        "suspicious_ci_edits": sum(1 for e in evaluations if e["suspicious_ci_edit"]),
        "agent_runs": sum(1 for e in evaluations if e["agent_triggered"]),
        "evaluations": evaluations,
    }
