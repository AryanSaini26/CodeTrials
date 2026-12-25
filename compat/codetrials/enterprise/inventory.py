"""Enterprise inventory builder (v2.3).

Aggregates the integration artifacts (GitHub agent activity, MCP inventory, CI events, secret
scopes, repos, policy) into a single public-safe inventory of the agent/tool/repo/CI/secret surface.
Missing integrations are represented as partial; unknown assets are counted honestly; every asset
carries a risk bucket. No repo names, logins, URLs, paths, or secrets — buckets, hashes, categories.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import cast

from codetrials.enterprise.common import find_forbidden_keys, make_id

# The latest-pointer artifacts the inventory is built from.
INVENTORY_INPUTS: tuple[str, ...] = (
    "github-agent-activity.json",
    "github-events.json",
    "mcp-inventory.json",
    "ci-events.json",
    "secrets-provider.json",
    "enterprise-policy.yaml",
)


def load_inputs(repo_root: Path) -> dict[str, object]:
    """Load the inventory input artifacts from the enterprise store (missing -> absent)."""
    from codetrials.enterprise.store import load_latest

    inputs: dict[str, object] = {}
    for name in INVENTORY_INPUTS:
        value = load_latest(repo_root, name)
        if value is not None:
            inputs[name] = value
    return inputs


def _int(value: object, default: int = 0) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else default


def build_inventory(inputs: dict[str, object]) -> dict[str, object]:
    """Build a public-safe enterprise inventory from loaded integration artifacts."""
    agent_activity = cast("dict[str, object]", inputs.get("github-agent-activity.json", {}) or {})
    github_events = cast("dict[str, object]", inputs.get("github-events.json", {}) or {})
    mcp = cast("dict[str, object]", inputs.get("mcp-inventory.json", {}) or {})
    ci = cast("dict[str, object]", inputs.get("ci-events.json", {}) or {})
    secrets = cast("dict[str, object]", inputs.get("secrets-provider.json", {}) or {})
    policy_present = "enterprise-policy.yaml" in inputs

    # Distinct repos (buckets) from github events.
    repo_hashes: set[str] = set()
    for event in cast("list[object]", github_events.get("events", [])):
        if isinstance(event, dict):
            repo_hash = str(cast("dict[str, object]", event).get("repo_hash", ""))
            if repo_hash:
                repo_hashes.add(repo_hash)

    # CI workflows (buckets) from ci events.
    workflow_buckets: dict[str, int] = {}
    for run in cast("list[object]", ci.get("runs", [])):
        if isinstance(run, dict):
            bucket = str(cast("dict[str, object]", run).get("workflow_bucket", "unknown"))
            workflow_buckets[bucket] = workflow_buckets.get(bucket, 0) + 1

    mcp_risk = cast("dict[str, object]", mcp.get("risk_summary", {}) or {})
    mcp_flags = cast("dict[str, object]", mcp.get("flag_summary", {}) or {})
    unknown_tools = _count_unknown_tools(mcp)
    signal_counts = cast("dict[str, object]", agent_activity.get("signal_counts", {}) or {})
    unknown_agents = _int(signal_counts.get("unknown"))

    assets = {
        "agent_identities": _int(agent_activity.get("distinct_agent_identities")),
        "repos": len(repo_hashes),
        "mcp_servers": _int(mcp.get("server_count")),
        "tools": _int(mcp.get("tool_count")),
        "ci_workflows": sum(workflow_buckets.values()),
        "secret_scopes": len(cast("list[object]", secrets.get("scopes", []) or [])),
    }
    present = [name for name in INVENTORY_INPUTS if name in inputs]
    coverage = "complete" if len(present) == len(INVENTORY_INPUTS) else (
        "partial" if present else "empty")

    return {
        "inventory_id": make_id("ctentinv", [sorted(assets.items()), coverage]),
        "coverage": coverage,
        "integrations_present": present,
        "assets": assets,
        "mcp_risk_summary": {str(k): _int(v) for k, v in mcp_risk.items()},
        "mcp_flag_summary": {str(k): _int(v) for k, v in mcp_flags.items()},
        "ci_workflow_buckets": workflow_buckets,
        "agent_signal_counts": {str(k): _int(v) for k, v in signal_counts.items()},
        "policy_present": policy_present,
        "unknown_assets": {
            "tools": unknown_tools,
            "agents": unknown_agents,
        },
        "risk_bucket": _overall_risk(mcp_risk, unknown_tools),
    }


def _count_unknown_tools(mcp: dict[str, object]) -> int:
    count = 0
    for tool in cast("list[object]", mcp.get("tools", [])):
        if isinstance(tool, dict) and str(
                cast("dict[str, object]", tool).get("tool_category")) == "unknown":
            count += 1
    return count


def _overall_risk(mcp_risk: dict[str, object], unknown_tools: int) -> str:
    if _int(mcp_risk.get("critical")) or unknown_tools >= 2:
        return "critical"
    if _int(mcp_risk.get("high")) or unknown_tools:
        return "high"
    if _int(mcp_risk.get("medium")):
        return "medium"
    return "low"


def explain_inventory(inventory: dict[str, object]) -> str:
    assets = cast("dict[str, object]", inventory.get("assets", {}))
    unknown = cast("dict[str, object]", inventory.get("unknown_assets", {}))
    return (
        f"Inventory {inventory.get('inventory_id')} ({inventory.get('coverage')} coverage): "
        f"{_int(assets.get('agent_identities'))} agent identities, "
        f"{_int(assets.get('repos'))} repos, {_int(assets.get('mcp_servers'))} MCP servers, "
        f"{_int(assets.get('tools'))} tools, {_int(assets.get('ci_workflows'))} CI workflows, "
        f"{_int(assets.get('secret_scopes'))} secret scopes. Unknown assets: "
        f"{_int(unknown.get('tools'))} tools, {_int(unknown.get('agents'))} agents. "
        f"Overall risk: {inventory.get('risk_bucket')}."
    )


def build_report(inventory: dict[str, object]) -> str:
    assets = cast("dict[str, object]", inventory.get("assets", {}))
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in sorted(assets.items()))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — enterprise inventory</title></head><body>"
        "<h1>Enterprise inventory (public-safe)</h1>"
        f"<p>Coverage: {html.escape(str(inventory.get('coverage')))} · "
        f"Overall risk: {html.escape(str(inventory.get('risk_bucket')))}</p>"
        "<table border='1' cellpadding='6'><tr><th>Asset</th><th>Count</th></tr>"
        f"{rows}</table>"
        "<p><em>Counts, buckets, and categories only — no repo names, logins, URLs, or "
        "secrets.</em></p></body></html>\n"
    )


def inventory_is_safe(inventory: dict[str, object]) -> bool:
    return find_forbidden_keys(inventory) == []
