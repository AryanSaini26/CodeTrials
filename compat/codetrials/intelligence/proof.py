"""Intelligence proof report: visualize the improvement loop for investors/customers.

Renders the strategic proof metrics into a self-contained HTML report that shows
the compounding loop — observe → fingerprint → advise → update → prevent. Demo data
is clearly labeled; nothing is fabricated.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.intelligence.metrics import IntelligenceMetrics, compute_intelligence_metrics

_LOOP = (
    "Observe (aggregate buckets)",
    "Fingerprint (recurring failures)",
    "Advise (signed advisories)",
    "Update (signed packs)",
    "Prevent (blocked in customer repos)",
)


def intelligence_proof_html(metrics: IntelligenceMetrics) -> str:
    demo_banner = (
        "<p style='background:#fffae6;padding:8px'>Demo data — no real usage yet. "
        "Metrics are honest zeros, never fabricated.</p>" if metrics.is_demo else ""
    )
    loop = "".join(f"<li>{step}</li>" for step in _LOOP)
    rows = "".join(
        f"<tr><td>{label}</td><td>{value}</td></tr>"
        for label, value in (
            ("Contributions", metrics.contributions_count),
            ("Advisories generated", metrics.advisories_generated),
            ("Packs installed", f"{metrics.packs_updated} / {metrics.packs_available}"),
            ("Risks prevented", metrics.risks_prevented_by_update),
            ("False-positive reduction signals", metrics.false_positive_reduction),
            ("Update adoption", f"{metrics.policy_update_adoption:.0%}"),
            ("Agent drift events", metrics.agent_drift_events_detected),
            ("Certifications generated", metrics.certifications_generated),
            ("Consortium reports", metrics.consortium_reports_generated),
        )
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Intelligence Network — proof</title></head><body>"
        "<h1>CodeTrials Intelligence Network</h1>"
        f"{demo_banner}"
        "<h2>The compounding loop</h2>"
        f"<ol>{loop}</ol>"
        "<h2>Metrics</h2>"
        f"<table border='1' cellpadding='6'>{rows}</table>"
        "<p><em>Every metric is computed from local data. Privacy-safe aggregates only; "
        "no source code, diffs, prompts, paths, or identities are ever collected.</em></p>"
        "</body></html>\n"
    )


def write_proof_report(repo_root: Path, out_path: Path) -> Path:
    metrics = compute_intelligence_metrics(repo_root)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(intelligence_proof_html(metrics), encoding="utf-8")
    return out_path
