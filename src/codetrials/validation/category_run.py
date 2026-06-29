"""Shared per-category validation run + report.

Each validation class (auth/IDOR, injection, file-access, SSRF, dependency, supply-chain)
generates a category campaign, runs it in the kernel, persists the run, and renders a
public-safe HTML report. This keeps the per-category CLI commands thin and consistent.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.validation.campaign import generate_by_category
from codetrials.validation.runner import RunResult, run_campaign

_CATEGORY_TITLES = {
    "broken_access_control": "Broken access control / IDOR",
    "idor": "IDOR",
    "sqli": "Injection",
    "xss": "XSS",
    "path_traversal": "Path traversal / file access",
    "command_injection": "Command injection",
    "ssrf": "SSRF / egress",
    "dependency_reachability": "Dependency reachability",
    "supply_chain": "Supply-chain / CI integrity",
}


def run_category(repo_root: Path, category: str, *, mode: str = "enforce") -> RunResult:
    from codetrials.appsec_twin.store import load_latest, repo_ref_hash
    from codetrials.validation.store import init_layout, save_record

    from typing import cast

    manifest = load_latest(repo_root, "twin-manifest.json")
    twin_id = (
        str(cast("dict[str, object]", manifest).get("twin_id", ""))
        if isinstance(manifest, dict)
        else f"twin_{repo_ref_hash(repo_root)[:12]}"
    )
    campaign = generate_by_category(twin_id, category)
    result = run_campaign(repo_root, campaign, mode=mode)
    init_layout(repo_root)
    save_record(repo_root, "runs", result.run_id, result.to_dict())
    return result


def category_report_html(category: str, result: RunResult) -> str:
    title = _CATEGORY_TITLES.get(category, category)
    rows = "".join(
        f"<tr><td>{r.scenario_id}</td><td>{r.status}</td>"
        f"<td>{r.reason_code or ''}</td><td>{r.decision}</td></tr>"
        for r in result.results
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{title} validation</title></head><body>"
        f"<h1>CodeTrials {title} validation</h1>"
        f"<p>Run {result.run_id} · status {result.status} · "
        f"{len(result.validated)} validated, {len(result.not_reproduced)} not reproduced.</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Status</th>"
        f"<th>Reason</th><th>Decision</th></tr>{rows}</table>"
        "<p><em>Local-twin-only validation; non-harmful payloads; categories and hashes only."
        "</em></p></body></html>\n"
    )
