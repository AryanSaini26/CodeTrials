"""Agent FinOps policy and budget guardrails.

Configurable cost governance for AI-agent usage: a YAML policy declares budget limit buckets and
actions for the monthly total, per-agent, and per-task-category. Evaluation compares observed cost
buckets against the policy and emits budget reason codes. Buckets and actions only — no billed
amounts, currencies of record, or private data.
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.rollout.common import make_id
from codetrials.rollout.cost import CostAnalysis

_LIMIT_ORDER: dict[str, int] = {"low": 1, "medium": 2, "high": 3}
_ACTIONS: frozenset[str] = frozenset({
    "warn", "require_budget_approval", "require_human_review", "restrict_agent",
})


def default_finops_policy() -> dict[str, object]:
    return {
        "version": "1.0",
        "budgets": {
            "monthly_total": {"limit_bucket": "medium", "action": "require_budget_approval"},
            "per_agent": {
                "claude-code": {"limit_bucket": "medium", "action": "warn"},
                "codex": {"limit_bucket": "high", "action": "require_budget_approval"},
            },
            "per_task_category": {
                "docs": {"limit_bucket": "low", "action": "warn"},
                "bugfix": {"limit_bucket": "medium", "action": "warn"},
                "auth_change": {"limit_bucket": "low", "action": "require_human_review"},
            },
        },
    }


def finops_policy_to_yaml(policy: dict[str, object]) -> str:
    return yaml.safe_dump(policy, sort_keys=True, default_flow_style=False)


def load_finops_policy(text: str) -> dict[str, object]:
    raw = yaml.safe_load(text)
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}


def validate_finops_policy(policy: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if str(policy.get("version", "")) == "":
        errors.append("version required")
    budgets = policy.get("budgets")
    if not isinstance(budgets, dict):
        errors.append("budgets section required")
        return errors
    budgets_d = cast("dict[str, object]", budgets)
    monthly = budgets_d.get("monthly_total")
    if not isinstance(monthly, dict):
        errors.append("budgets.monthly_total required")
    for section in ("monthly_total", "per_agent", "per_task_category"):
        node = budgets_d.get(section)
        if node is None:
            continue
        if not isinstance(node, dict):
            errors.append(f"budgets.{section} must be a mapping")
            continue
        entries = ([cast("dict[str, object]", node)] if section == "monthly_total"
                   else list(cast("dict[str, object]", node).values()))
        for entry in entries:
            if not isinstance(entry, dict):
                errors.append(f"budgets.{section} entries must be mappings")
                continue
            entry_d = cast("dict[str, object]", entry)
            if str(entry_d.get("limit_bucket")) not in _LIMIT_ORDER:
                errors.append(f"invalid limit_bucket in budgets.{section}")
            if str(entry_d.get("action")) not in _ACTIONS:
                errors.append(f"invalid action in budgets.{section}")
    return errors


def _exceeds(observed: str, limit: str) -> bool:
    return _LIMIT_ORDER.get(observed, 0) > _LIMIT_ORDER.get(limit, 3)


def evaluate_finops(policy: dict[str, object], cost: CostAnalysis) -> dict[str, object]:
    """Evaluate observed cost buckets against a FinOps policy."""
    budgets = policy.get("budgets", {})
    budgets_d = cast("dict[str, object]", budgets) if isinstance(budgets, dict) else {}
    findings: list[dict[str, object]] = []
    reason_codes: set[str] = set()

    monthly = budgets_d.get("monthly_total", {})
    if isinstance(monthly, dict):
        limit = str(cast("dict[str, object]", monthly).get("limit_bucket", "medium"))
        action = str(cast("dict[str, object]", monthly).get("action", "warn"))
        if _exceeds(cost.overall_cost_bucket, limit):
            findings.append({"scope": "monthly_total", "bucket": "org",
                             "observed": cost.overall_cost_bucket, "limit": limit,
                             "action": action})
            reason_codes.add("BUDGET_THRESHOLD_EXCEEDED")

    per_agent = budgets_d.get("per_agent", {})
    if isinstance(per_agent, dict):
        for agent, entry in cast("dict[str, object]", per_agent).items():
            if not isinstance(entry, dict):
                continue
            limit = str(cast("dict[str, object]", entry).get("limit_bucket", "medium"))
            action = str(cast("dict[str, object]", entry).get("action", "warn"))
            observed = cost.agent_cost_bucket.get(str(agent), "unknown")
            if _exceeds(observed, limit):
                findings.append({"scope": "per_agent", "bucket": str(agent),
                                 "observed": observed, "limit": limit, "action": action})
                reason_codes.add("BUDGET_THRESHOLD_EXCEEDED")

    per_category = budgets_d.get("per_task_category", {})
    if isinstance(per_category, dict):
        for category, entry in cast("dict[str, object]", per_category).items():
            if not isinstance(entry, dict):
                continue
            limit = str(cast("dict[str, object]", entry).get("limit_bucket", "medium"))
            action = str(cast("dict[str, object]", entry).get("action", "warn"))
            observed = cost.task_category_cost_bucket.get(str(category), "unknown")
            if _exceeds(observed, limit):
                findings.append({"scope": "per_task_category", "bucket": str(category),
                                 "observed": observed, "limit": limit, "action": action})
                reason_codes.add("BUDGET_THRESHOLD_EXCEEDED")

    return {
        "evaluation_id": make_id("ctfinops", [cost.cost_id, findings]),
        "schema_version": "1.0",
        "findings": findings,
        "exceeded": bool(findings),
        "reason_codes": sorted(reason_codes),
        "confidence": cost.confidence,
        "note": "Budget evaluation uses bucketed estimates; no billed spend is disclosed.",
    }


def finops_report_html(evaluation: dict[str, object]) -> str:
    import html

    raw_findings = evaluation.get("findings", [])
    findings = cast("list[dict[str, object]]", raw_findings) \
        if isinstance(raw_findings, list) else []
    rows = "".join(
        f"<tr><td>{html.escape(str(f.get('scope')))}</td>"
        f"<td>{html.escape(str(f.get('bucket')))}</td>"
        f"<td>{html.escape(str(f.get('observed')))}</td>"
        f"<td>{html.escape(str(f.get('limit')))}</td>"
        f"<td>{html.escape(str(f.get('action')))}</td></tr>"
        for f in findings
    ) or "<tr><td colspan='5'>Within budget</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Agent FinOps</title></head><body>"
        "<h1>Agent FinOps evaluation</h1>"
        f"<p>Exceeded: <strong>{html.escape(str(evaluation.get('exceeded')))}</strong></p>"
        "<table border='1' cellpadding='6'><tr><th>Scope</th><th>Bucket</th><th>Observed</th>"
        f"<th>Limit</th><th>Action</th></tr>{rows}</table>"
        "<p><em>Bucketed estimates only — no billed spend disclosed.</em></p>"
        "</body></html>\n"
    )
