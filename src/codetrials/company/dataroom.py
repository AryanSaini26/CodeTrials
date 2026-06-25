"""Investor/acquirer data room — real local metrics, no fabricated traction."""

from __future__ import annotations

import zipfile
from pathlib import Path

from codetrials.company.metrics import collect_founder_metrics, render_weekly_report

_PRODUCT_OVERVIEW = """\
# Product overview

CodeTrials is the independent trust layer for AI coding agents. It answers one
question for engineering teams: can this AI coding agent safely modify our
codebase? It evaluates agent-generated changes independently — hidden checks,
security analysis, a policy gate, and tamper-evident evidence — without taking
custody of source code.
"""

_ARCHITECTURE = """\
# Technical architecture

Local-first CLI engine + sandboxed runner + verification/policy gate + evidence
bundles, with an optional hosted report backend that stores only redacted
summaries. Self-hostable end to end. See docs/architecture.md.
"""

_MARKET = """\
# Market thesis

AI coding agents now open pull requests directly. The bottleneck shifts from
writing code to trusting it. Vendors grade their own work; teams need an
independent auditor. CodeTrials is that layer — neutral across Claude, Codex,
Copilot, Cursor, and Devin.
"""

_COMPETITIVE = """\
# Competitive landscape

CodeTrials does not compete with the agents (the workers). It is the auditor,
verifier, security gate, and benchmark. Adjacent tools (Semgrep, Snyk, CI) are
inputs CodeTrials can import, not substitutes for independent agent evaluation.
"""

_PILOT_PIPELINE = """\
# Pilot pipeline

Pipeline is tracked locally via `codetrials pilot` and `codetrials leads`. See
traction-metrics.md for current counts pulled from local data. Pilots run a full
lifecycle from intake to a renewal decision.
"""

_PRICING = """\
# Pricing

Pricing hypotheses (not enforced): free design partner, private reports
($500-$2000), team beta ($299/mo), self-hosted beta ($999/mo), enterprise
custom. See docs/pricing.md.
"""

_SECURITY = """\
# Security overview

Local-first; source/diffs/logs/secrets never leave by default; redaction proven
by `codetrials security redaction-test`. SOC 2 readiness mapping exists (not
certified). See docs/security/ and the procurement package.
"""

_ROADMAP = """\
# Roadmap

Near term: deepen integrations, grow the Agent Trust Index sample, harden the
hosted beta. Deferred until pilot feedback: full SSO suite, formal SOC 2,
Kubernetes, marketplace purchase flow, overage billing.
"""

_ACQUISITION = """\
# Acquisition thesis

CodeTrials accumulates a defensible asset: an independent, anti-overclaiming
benchmark of agent trustworthiness plus the evaluation engine that produces it.
That data and the buyer relationships around agent governance are strategically
interesting to platforms shipping or governing coding agents.
"""

_STATIC_DOCS: dict[str, str] = {
    "product-overview.md": _PRODUCT_OVERVIEW,
    "technical-architecture.md": _ARCHITECTURE,
    "market-thesis.md": _MARKET,
    "competitive-landscape.md": _COMPETITIVE,
    "pilot-pipeline.md": _PILOT_PIPELINE,
    "pricing.md": _PRICING,
    "security-overview.md": _SECURITY,
    "roadmap.md": _ROADMAP,
    "acquisition-thesis.md": _ACQUISITION,
}


def _traction_markdown(repo_root: Path) -> str:
    metrics = collect_founder_metrics(repo_root)
    return render_weekly_report(metrics).replace(
        "# CodeTrials weekly founder report", "# Traction metrics (from local data)"
    )


def _benchmark_markdown(repo_root: Path) -> str:
    try:
        from codetrials.trust_index import list_editions

        editions = list_editions(repo_root)
    except Exception:
        editions = []
    if not editions:
        return (
            "# Benchmark results\n\n"
            "No Trust Index edition has been published yet. Create one with "
            "`codetrials trust-index create <edition>` and run it. Results here are "
            "intentionally blank rather than fabricated.\n"
        )
    return (
        "# Benchmark results\n\n"
        f"Trust Index editions available locally: {', '.join(editions)}.\n"
        "Publish a static site with `codetrials trust-index publish <edition>`.\n"
    )


def build_data_room(repo_root: Path, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    readme = (
        "# CodeTrials data room\n\n"
        "Materials for investor/acquirer review. Traction metrics are pulled from "
        "local data; anything not tracked is labeled honestly and never "
        "fabricated.\n"
    )
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.md", readme)
        for name, content in _STATIC_DOCS.items():
            archive.writestr(name, content)
        archive.writestr("traction-metrics.md", _traction_markdown(repo_root))
        archive.writestr("benchmark-results.md", _benchmark_markdown(repo_root))
    return out_path
