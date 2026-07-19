"""Offline HTML dashboard rendering for AuditOps v4.6."""

from __future__ import annotations

import html
from collections.abc import Mapping
from typing import cast

from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.surfaces import frontend_routes


def render_dashboard(summary: dict[str, object]) -> str:
    """Render a self-contained source-free AuditOps dashboard."""

    areas = summary.get("areas", {})
    rows = ""
    if isinstance(areas, Mapping):
        typed = cast("Mapping[str, object]", areas)
        rows = "".join(
            "<tr>"
            f"<td>{html.escape(key)}</td>"
            "<td>"
            f"<a href='{html.escape(_route_for(key))}'>{html.escape(_status_for(value))}</a>"
            "</td>"
            "</tr>"
            for key, value in sorted(typed.items())
        )
    commercial = summary.get("commercial_state", {})
    state = "fixture_research"
    if isinstance(commercial, Mapping):
        state = str(cast("Mapping[str, object]", commercial).get("state", state))
    route_rows = "".join(
        f"<li><a href='{html.escape(route['route'])}'>{html.escape(route['label'])}</a></li>"
        for route in frontend_routes()
    )
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AuditOps</title>"
        "<style>body{font-family:system-ui;margin:2rem;max-width:1040px}"
        "table{border-collapse:collapse}td,th{border:1px solid #ddd;padding:.4rem}"
        "code{background:#f6f8fa;padding:.1rem .25rem}</style></head><body>"
        "<h1>CodeTrials AuditOps</h1>"
        "<p>Source-free local dashboard for technical testing operations.</p>"
        f"<p>Commercial state: <code>{html.escape(state)}</code></p>"
        "<h2>Workflow areas</h2><table><tr><th>Area</th><th>Status</th></tr>"
        f"{rows}</table><h2>Focused demo routes</h2><ul>{route_rows}</ul>"
        "<p>No certification, accreditation, audit opinion, legal conclusion, or insurance "
        "decision is expressed.</p></body></html>\n"
    )
    assert_auditops_public_artifact(document, source="auditops-dashboard.html")
    return document


def _route_for(area: str) -> str:
    return f"/api/auditops/v1/{area}"


def _status_for(value: object) -> str:
    if isinstance(value, Mapping):
        typed = cast("Mapping[str, object]", value)
        for key in ("status", "current_status", "signature_status", "overall_state"):
            if key in typed:
                return str(typed[key])
    return "available"
