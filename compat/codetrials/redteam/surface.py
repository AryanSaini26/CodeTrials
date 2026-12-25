"""Red-team attack surface model (v2.4).

Projects the v2.3 enterprise inventory (plus optional Skillchain/WorkGraph/release hints) into a
unified, public-safe attack surface: which surfaces exist, how many assets, their risk buckets, and
which are unknown. Missing sections are represented as partial; malformed inventory degrades safely.
Public-safe: counts, buckets, and categories only — no repo names, logins, URLs, paths, or secrets.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.redteam.common import find_forbidden_keys, make_id
from codetrials.redteam.reasons import TARGET_SURFACES

# Surface sections tracked in the attack surface.
SURFACE_SECTIONS: tuple[str, ...] = (
    "agents", "mcp_servers", "tools", "repos", "github_app_permissions", "ci_workflows",
    "secret_scopes", "skillchain_packages", "workgraph_templates", "gateway_policies",
    "release_gates",
)


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def build_surface(
    inventory: dict[str, object], *, extra: dict[str, object] | None = None
) -> dict[str, object]:
    """Build a public-safe attack surface from an enterprise inventory (and optional extras)."""
    assets_raw = inventory.get("assets")
    assets = cast("dict[str, object]", assets_raw) if isinstance(assets_raw, dict) else {}
    extra = extra or {}

    sections: dict[str, int] = {
        "agents": _int(assets.get("agent_identities")),
        "mcp_servers": _int(assets.get("mcp_servers")),
        "tools": _int(assets.get("tools")),
        "repos": _int(assets.get("repos")),
        "github_app_permissions": _int(extra.get("github_app_permissions")) or 7,
        "ci_workflows": _int(assets.get("ci_workflows")),
        "secret_scopes": _int(assets.get("secret_scopes")),
        "skillchain_packages": _int(extra.get("skillchain_packages")),
        "workgraph_templates": _int(extra.get("workgraph_templates")),
        "gateway_policies": 1 if inventory.get("policy_present") else _int(
            extra.get("gateway_policies")),
        "release_gates": _int(extra.get("release_gates")),
    }

    # Which target surfaces are present (a surface is "present" if it has assets or is inventoried).
    present_surfaces = _present_surfaces(sections, inventory)
    unknown = cast("dict[str, object]", inventory.get("unknown_assets", {}) or {})
    unknown_assets = {
        "tools": _int(unknown.get("tools")),
        "agents": _int(unknown.get("agents")),
    }
    coverage = _coverage(inventory, sections)
    risk = _risk_bucket(inventory, unknown_assets)

    return {
        "surface_id": make_id("ctrtsurf", [sorted(sections.items()), coverage]),
        "coverage": coverage,
        "present_surfaces": present_surfaces,
        "sections": sections,
        "unknown_assets": unknown_assets,
        "risk_bucket": risk,
        "source_inventory_coverage": str(inventory.get("coverage", "unknown")),
    }


def _present_surfaces(sections: dict[str, int], inventory: dict[str, object]) -> list[str]:
    present: list[str] = []
    if sections["tools"] or sections["mcp_servers"]:
        present.append("mcp")
    if sections["repos"] or sections["github_app_permissions"]:
        present.append("github")
    if sections["ci_workflows"]:
        present.append("ci")
    if sections["skillchain_packages"]:
        present.append("skillchain")
    if sections["workgraph_templates"]:
        present.append("workgraph")
    if sections["gateway_policies"] or sections["secret_scopes"]:
        present.append("gateway")
    if sections["release_gates"]:
        present.append("release")
    return [s for s in present if s in TARGET_SURFACES]


def _coverage(inventory: dict[str, object], sections: dict[str, int]) -> str:
    if not inventory:
        return "empty"
    populated = sum(1 for v in sections.values() if v)
    if populated == 0:
        return "empty"
    if populated >= len(sections) - 3:
        return "complete"
    return "partial"


def _risk_bucket(inventory: dict[str, object], unknown: dict[str, int]) -> str:
    source_risk = str(inventory.get("risk_bucket", "unknown"))
    if source_risk == "critical" or _int(unknown.get("tools")) >= 2:
        return "critical"
    if source_risk == "high" or _int(unknown.get("tools")) or _int(unknown.get("agents")):
        return "high"
    if source_risk == "medium":
        return "medium"
    if source_risk in {"low", "unknown"} and not inventory:
        return "unknown"
    return source_risk if source_risk in {"low", "medium"} else "medium"


def explain_surface(surface: dict[str, object]) -> str:
    sections = cast("dict[str, object]", surface.get("sections", {}))
    present = cast("list[object]", surface.get("present_surfaces", []))
    return (
        f"Attack surface {surface.get('surface_id')} ({surface.get('coverage')} coverage): "
        f"surfaces present = {', '.join(str(p) for p in present) or 'none'}; "
        f"{_int(sections.get('tools'))} tools, {_int(sections.get('agents'))} agents, "
        f"{_int(sections.get('repos'))} repos, {_int(sections.get('ci_workflows'))} CI workflows. "
        f"Overall risk: {surface.get('risk_bucket')}."
    )


def build_report(surface: dict[str, object]) -> str:
    sections = cast("dict[str, object]", surface.get("sections", {}))
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in sorted(sections.items()))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — attack surface</title></head><body>"
        "<h1>Attack surface (public-safe)</h1>"
        f"<p>Coverage: {html.escape(str(surface.get('coverage')))} · "
        f"Overall risk: {html.escape(str(surface.get('risk_bucket')))}</p>"
        "<table border='1' cellpadding='6'><tr><th>Surface</th><th>Assets</th></tr>"
        f"{rows}</table>"
        "<p><em>Counts, buckets, and categories only — no repo names, logins, URLs, or "
        "secrets.</em></p></body></html>\n"
    )


def surface_is_safe(surface: dict[str, object]) -> bool:
    return find_forbidden_keys(surface) == []
