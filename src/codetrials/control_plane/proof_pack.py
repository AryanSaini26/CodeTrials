"""Assemble a funding-ready proof pack from real product data.

Real traction is pulled from local data and clearly separated from demo/narrative
material. Zero metrics are reported as zero with next actions — never faked.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from codetrials.control_plane.fundraising import (
    fundraising_status,
    fundraising_status_markdown,
)
from codetrials.control_plane.market import (
    render_acquisition_map,
    render_competitor_comparison,
)

_MARKET_THESIS = """\
# Market thesis

AI coding agents (Claude Code, Codex, Copilot, Cursor, Devin-style, OpenHands)
now open pull requests directly. The bottleneck shifts from writing code to
trusting it. Teams lack independent control and evidence over agent work.
CodeTrials is the independent control plane: pre-action enforcement plus
org-wide AI engineering governance.
"""

_TECHNICAL_MOAT = """\
# Technical moat

1. Real-time pre-action enforcement, not post-hoc reports.
2. Repo-aware policy (PRs, CODEOWNERS, CI, tests, dependencies).
3. Intent-bound permissions that narrow — never expand — policy.
4. Staged/transactional code changes.
5. Agent trust routing and shadow evaluation data.
6. Repo risk graph and enterprise change-risk scoring.
7. Signed agent attestations and AI-SBOM.
8. Runtime SDK/API for vendor integration.
9. Every action carries a reason code and signed evidence.
"""

_SECURITY_POSITIONING = """\
# Security positioning

Local-first and self-hostable. Source code, raw diffs, and logs never leave the
environment by default; only redacted summaries are shared if opted in. Evidence
bundles, audit log, SOC 2 readiness mapping (not certified), retention/deletion,
and a redaction proof (`codetrials security redaction-test`).
"""

_WHY_NOW = """\
# Why now

Agent-authored PRs are arriving in real repos today, faster than review and
governance can keep up. The window to become the independent trust layer is open
now, before each agent vendor's walled garden becomes the default.
"""


def build_proof_pack(repo_root: Path, out_path: Path) -> Path:
    from codetrials.company.metrics import collect_founder_metrics, render_weekly_report

    out_path.parent.mkdir(parents=True, exist_ok=True)
    founder = collect_founder_metrics(repo_root)
    usage_metrics = {
        m.label: m.value for m in founder.metrics
    }
    traction_md = render_weekly_report(founder).replace(
        "# CodeTrials weekly founder report", "# Traction metrics (real, from local data)"
    )
    fundraising_md = fundraising_status_markdown(repo_root)
    status = fundraising_status(repo_root)

    readme = (
        "# CodeTrials funding proof pack\n\n"
        "Real traction is pulled from local data and labeled as such; anything not "
        "tracked is shown as unknown/zero with a next action — never fabricated. "
        "Narrative material (market thesis, moat, competitor comparison) is clearly "
        "separated from real metrics.\n\n"
        f"Fundraising progress: {status['done']}/{status['total']} milestones.\n"
    )

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.md", readme)
        # Real product data:
        archive.writestr("usage-metrics.json", json.dumps(usage_metrics, indent=2) + "\n")
        archive.writestr("traction-metrics.md", traction_md)
        archive.writestr("fundraising-status.md", fundraising_md)
        # Narrative / positioning (clearly separated):
        archive.writestr("market-thesis.md", _MARKET_THESIS)
        archive.writestr("technical-moat.md", _TECHNICAL_MOAT)
        archive.writestr("security-positioning.md", _SECURITY_POSITIONING)
        archive.writestr("why-now.md", _WHY_NOW)
        archive.writestr("competitor-comparison.md", render_competitor_comparison())
        archive.writestr("acquisition-map.md", render_acquisition_map())
        archive.writestr(
            "runtime-demo-summary.md",
            "# Runtime demo\n\nSee `codetrials demo run --scenario runtime-enforcement`: "
            "an unsafe agent action is blocked before execution.\n",
        )
        archive.writestr(
            "control-plane-demo-summary.md",
            "# Control-plane demo\n\nDiscover agent activity, classify PRs, install a "
            "GitHub required check, and generate board/CISO reports.\n",
        )
        archive.writestr("roadmap.md", "# Roadmap\n\nSee CHANGELOG.md and docs/ for the path "
                         "from v0.10 toward v1.0.\n")
    return out_path
