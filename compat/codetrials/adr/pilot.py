"""ADR pilot package (Phase 40).

Generates a design-partner-ready ADR package: buyer one-pager, security-review FAQ, quickstart,
privacy notes, and sample artifacts. No fake traction or customer claims. All samples are
local/fixture data.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.adr.demo_fixture import build_demo_fixture
from codetrials.adr.export import render_alert
from codetrials.adr.investigate import render_markdown as render_timeline_md
from codetrials.adr.report import build_report_data
from codetrials.adr.report import render_html as render_report_html

PILOT_FILES: tuple[str, ...] = (
    "README.md",
    "install.md",
    "privacy.md",
    "quickstart.md",
    "buyer-one-pager.md",
    "security-review-faq.md",
    "sample-adr-report.html",
    "sample-risk-score.json",
    "sample-incident-timeline.md",
    "sample-response-plan.json",
    "sample-soc-alert.json",
    "sample-proof.json",
    "sample-email.md",
    "feedback-form.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
)


def build_pilot_package(out_dir: Path, scenario: str = "risky-agent-session") -> Path:
    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)

    report_data = build_report_data({
        "telemetry-manifest.json": {"sources_present": 2, "sources_total": 13},
        "agent-sessions.json": fixture["sessions"],
        "detection-results.json": fixture["detections"],
        "adr-incidents.json": fixture["incidents"],
        "risk-score.json": fixture["score"],
        "response-plan.json": fixture["response_plan"],
        "response-result.json": fixture["response_result"],
        "adr-proof.json": fixture["proof"],
    })

    writes: dict[str, str] = {
        "README.md": _readme(),
        "install.md": _install(),
        "privacy.md": _privacy(),
        "quickstart.md": _quickstart(),
        "buyer-one-pager.md": _buyer_one_pager(),
        "security-review-faq.md": _security_faq(),
        "sample-adr-report.html": render_report_html(report_data),
        "sample-risk-score.json": json.dumps(fixture["score"], indent=2, sort_keys=True) + "\n",
        "sample-incident-timeline.md": render_timeline_md(
            fixture["timeline"]),  # type: ignore[arg-type]
        "sample-response-plan.json": json.dumps(
            fixture["response_plan"], indent=2, sort_keys=True) + "\n",
        "sample-soc-alert.json": render_alert(fixture["alert"], "generic-json"),  # type: ignore[arg-type]
        "sample-proof.json": json.dumps(fixture["proof"], indent=2, sort_keys=True) + "\n",
        "sample-email.md": _sample_email(),
        "feedback-form.md": _feedback_form(),
        "demo-script-3min.md": _demo_script_3min(),
        "demo-script-10min.md": _demo_script_10min(),
    }
    for name, text in writes.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    return out_dir


def build_pilot_report(out_path: Path, scenario: str = "risky-agent-session") -> Path:
    fixture = build_demo_fixture(scenario)
    data = build_report_data({
        "telemetry-manifest.json": {"sources_present": 2, "sources_total": 13},
        "agent-sessions.json": fixture["sessions"],
        "detection-results.json": fixture["detections"],
        "adr-incidents.json": fixture["incidents"],
        "risk-score.json": fixture["score"],
        "adr-proof.json": fixture["proof"],
    })
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_report_html(data), encoding="utf-8")
    return out_path


def _readme() -> str:
    return (
        "# CodeTrials Agent Detection & Response — pilot package\n\n"
        "Detection and response for AI coding agents across GitHub, MCP tools, CI, secrets, "
        "skills, WorkGraphs, and gateway events. This pilot package contains a buyer one-pager, a "
        "security-review FAQ, a quickstart, and sample artifacts (all local/fixture data).\n")


def _install() -> str:
    return (
        "# Install\n\n"
        "```bash\nuv sync --all-groups\nuv run codetrials adr --help\n```\n\n"
        "ADR is local-first and fixture-first; no external services are required.\n")


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "Public artifacts contain only categories, buckets, decisions, reason codes, artifact "
        "hashes, and signatures. They never contain source code, diffs, logs, traces, prompts, "
        "file paths, repo names, company names, usernames, emails, secrets, customer data, or "
        "individual developer metrics. Every public artifact passes an automated forbidden-key "
        "check.\n")


def _quickstart() -> str:
    return (
        "# Quickstart\n\n"
        "```bash\n"
        "uv run codetrials adr init\n"
        "uv run codetrials adr ingest all\n"
        "uv run codetrials adr sessions build\n"
        "uv run codetrials adr detections pack init --profile github-mcp-ci\n"
        "uv run codetrials adr detect\n"
        "uv run codetrials adr correlate\n"
        "uv run codetrials adr incidents build\n"
        "uv run codetrials adr score\n"
        "uv run codetrials adr investigate incident_001\n"
        "uv run codetrials adr response-plan incident_001\n"
        "uv run codetrials adr respond incident_001 --dry-run\n"
        "uv run codetrials adr proof latest\n"
        "uv run codetrials adr report latest --out adr-report.html\n"
        "```\n")


def _buyer_one_pager() -> str:
    return (
        "# CodeTrials ADR — buyer one-pager\n\n"
        "**Problem.** AI coding agents now touch code, CI, credentials, MCP tools, and skills — "
        "but security teams have no way to see which agent sessions are risky or respond when they "
        "are.\n\n"
        "**Solution.** CodeTrials Agent Detection & Response ingests telemetry you already "
        "produce, normalizes agent sessions, detects risky behavior, correlates it into incidents, "
        "recommends confirm-gated responses, and produces signed evidence and SOC-ready alerts.\n\n"
        "**Why now.** Agent adoption is outpacing agent security. ADR is the "
        "detection-and-response layer for AI coding agents.\n\n"
        "**Proof.** Every finding is backed by a tamper-evident, independently verifiable proof.\n")


def _security_faq() -> str:
    return (
        "# Security review FAQ\n\n"
        "**Does ADR execute destructive actions?** No. Responses are confirm-gated and route to "
        "existing controls; fixture mode never mutates real systems.\n\n"
        "**Does ADR make network calls?** No. It is local-first and deterministic; tests make no "
        "live network calls.\n\n"
        "**What data leaves my environment?** Nothing by default. Public artifacts contain only "
        "categories, buckets, hashes, reason codes, and signatures.\n\n"
        "**Can I verify findings independently?** Yes — every run produces a signed proof you can "
        "verify offline.\n")


def _sample_email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Detection & response for your AI coding agents\n\n"
        "Hi <name>,\n\n"
        "Teams adopting AI coding agents are flying blind on agent security. CodeTrials ADR "
        "detects risky agent sessions across GitHub, MCP, CI, secrets, skills, and WorkGraphs, "
        "correlates them into incidents, and recommends confirm-gated responses — with signed, "
        "verifiable evidence. Would a 20-minute pilot walkthrough be useful?\n\n"
        "Thanks,\n<you>\n")


def _feedback_form() -> str:
    return (
        "# Pilot feedback\n\n"
        "- Which telemetry sources matter most to you?\n"
        "- Which detections were most/least useful?\n"
        "- Were the recommended responses appropriate?\n"
        "- What would block adoption?\n")


def _demo_script_3min() -> str:
    return (
        "# 3-minute pilot demo\n\n"
        "Ingest -> sessions -> detect -> correlate -> incident -> response plan -> signed proof.\n")


def _demo_script_10min() -> str:
    return (
        "# 10-minute pilot demo\n\n"
        "Walk the full ADR loop end to end, then export a Sigma alert and verify the proof "
        "offline.\n")
