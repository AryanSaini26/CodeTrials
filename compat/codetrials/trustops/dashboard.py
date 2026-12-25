"""Offline HTML dashboard rendering for TrustOps v4.5."""

from __future__ import annotations

import html
from collections.abc import Mapping
from typing import cast

from codetrials.trustops.privacy import assert_trustops_public_artifact


def render_dashboard(summary: dict[str, object]) -> str:
    """Render a self-contained source-free TrustOps dashboard."""

    answer_summary = summary.get("answer_summary", {})
    rows = ""
    if isinstance(answer_summary, Mapping):
        typed_summary = cast("Mapping[object, object]", answer_summary)
        rows = "".join(
            f"<tr><td>{html.escape(str(key))}</td><td>{html.escape(str(value))}</td></tr>"
            for key, value in sorted(typed_summary.items(), key=lambda item: str(item[0]))
        )
    comparison = summary.get("comparison", {})
    recommendation = ""
    if isinstance(comparison, Mapping):
        typed_comparison = cast("Mapping[str, object]", comparison)
        recommendation = html.escape(str(typed_comparison.get("recommendation", "none")))
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials TrustOps</title>"
        "<style>body{font-family:system-ui;margin:2rem;max-width:980px}"
        "table{border-collapse:collapse}td,th{border:1px solid #ddd;padding:.4rem}</style>"
        "</head><body><h1>CodeTrials TrustOps</h1>"
        "<p>Source-free local dashboard. Private review inputs are excluded.</p>"
        f"<p>Recommended review label: <strong>{recommendation}</strong></p>"
        "<h2>Answer support</h2><table><tr><th>Status</th><th>Count</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    assert_trustops_public_artifact(document, source="trustops-dashboard.html")
    return document
