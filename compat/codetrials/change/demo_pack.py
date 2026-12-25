"""Change assurance demo pack generator (Phase 14).

Writes a polished, deterministic, source-free demo pack from a demo fixture: every pipeline
artifact, the signed proof, PR comment, check JSON, report, plus demo scripts and a screenshot
checklist. Data is labeled local_demo; no fabricated customer, revenue, or production claims.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.change.demo_fixture import build_demo_fixture
from codetrials.change.github_artifacts import build_summary, render_check_run, render_pr_comment
from codetrials.change.report import build_report_data, render_markdown

DEMO_FILES: tuple[str, ...] = (
    "README.md",
    "change-record.json",
    "scanner-evidence.json",
    "agentic-context.json",
    "coactive-change-risk.json",
    "change-policy-decision.json",
    "change-evidence-bundle.json",
    "agentic-change-provenance.json",
    "change-assurance-proof.json",
    "change-assurance-report.html",
    "change-assurance-report.md",
    "change-pr-comment.md",
    "change-check.json",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "screenshot-checklist.md",
)


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    """Generate a change assurance demo pack for a scenario into ``out_dir``."""
    fixture = build_demo_fixture(scenario)
    artifacts = cast("dict[str, object]", fixture["artifacts"])
    out_dir.mkdir(parents=True, exist_ok=True)

    for name in ("change-record.json", "scanner-evidence.json", "agentic-context.json",
                 "coactive-change-risk.json", "change-policy-decision.json",
                 "change-evidence-bundle.json", "agentic-change-provenance.json"):
        _write(out_dir / name, artifacts.get(name, {}))
    _write(out_dir / "change-assurance-proof.json", fixture["proof"])
    report = artifacts.get("change-assurance-report.html")
    _write(out_dir / "change-assurance-report.html",
           report if isinstance(report, str) else "<html></html>")
    report_data = build_report_data(
        {**artifacts, "change-assurance-proof.json": fixture["proof"]}, proof_valid=True)
    _write(out_dir / "change-assurance-report.md", render_markdown(report_data))

    summary = build_summary({**artifacts, "change-assurance-proof.json": fixture["proof"]})
    _write(out_dir / "change-pr-comment.md", render_pr_comment(summary))
    _write(out_dir / "change-check.json", render_check_run(summary))

    recommendation = str(fixture["recommendation"])
    _write(out_dir / "demo-script-3min.md", _script_3min(scenario, recommendation))
    _write(out_dir / "demo-script-10min.md", _script_10min(scenario))
    _write(out_dir / "screenshot-checklist.md", _screenshot_checklist())
    _write(out_dir / "README.md", _readme(scenario, recommendation))
    return out_dir


def _readme(scenario: str, recommendation: str) -> str:
    return (
        "# CodeTrials change assurance demo pack\n\n"
        f"Scenario: **{scenario}** → recommendation **{recommendation}**. Local demo data only "
        "(labeled local_demo); not production, customer, or real data.\n\n"
        "CodeTrials is the source-free Agentic Change Assurance layer. Existing scanners check the "
        "code; CodeTrials proves whether the AI-agent-authored change process was trustworthy — by "
        "combining scanner status, agent/tool/MCP context, ADR/Trust/Gateway evidence, co-active "
        "change risk, a policy decision, and a signed proof, without storing any source code, "
        "diffs, prompts, logs, paths, repo names, URLs, or secrets.\n\n"
        "Files are in pipeline order: record → scanner evidence → context → conflicts → policy → "
        "evidence bundle → provenance → proof → report → PR comment/check.\n"
    )


def _script_3min(scenario: str, recommendation: str) -> str:
    return (
        "# 3-minute demo\n\n"
        f"Scenario: {scenario} (recommendation: {recommendation}).\n\n"
        "1. Show the source-free change record and the scanner evidence status.\n"
        "2. Show the agentic context (agent, MCP posture, gateway, ADR, trust gap).\n"
        "3. Show the policy decision and verify the signed proof.\n"
    )


def _script_10min(scenario: str) -> str:
    return (
        "# 10-minute demo\n\n"
        f"Scenario: {scenario}.\n\n"
        "Walk the whole pipeline: record → scanner evidence → context → co-active change risk → "
        "policy → evidence bundle → SLSA-inspired provenance → signed proof → PR comment/check → "
        "report. Emphasize complement-not-replace: CodeTrials records scanner status; it does not "
        "run or replace Snyk/Sonar/Semgrep/CodeQL.\n"
    )


def _screenshot_checklist() -> str:
    return (
        "# Screenshot checklist\n\n"
        "- [ ] `/change` overview + Evidence Graph\n"
        "- [ ] `/change/scanners` scanner evidence status\n"
        "- [ ] `/change/conflicts` co-active change risk\n"
        "- [ ] `/change/policy` recommendation + reasons\n"
        "- [ ] `/change/evidence` bundle + signed proof\n"
    )


def demo_pack_files() -> tuple[str, ...]:
    return DEMO_FILES
