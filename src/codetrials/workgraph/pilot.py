"""WorkGraph pilot package generator (Phase 37).

Creates design-partner-ready WorkGraph assets from real local output: README, install, privacy,
quickstart, a sample report, a sample playbook, a sample PR comment, an outreach email, a feedback
form, and demo scripts. No fake traction or customer claims.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.workgraph.demo_fixture import build_demo_fixture
from codetrials.workgraph.github_artifacts import render_pr_comment
from codetrials.workgraph.pipeline import build_proof
from codetrials.workgraph.playbook import compile_playbook
from codetrials.workgraph.report import build_report_html

PILOT_FILES: tuple[str, ...] = (
    "README.md", "install.md", "privacy.md", "quickstart.md", "sample-workgraph-report.html",
    "sample-playbook.yaml", "sample-pr-comment.md", "sample-email.md", "feedback-form.md",
    "demo-script-3min.md", "demo-script-10min.md",
)


def build_pilot_package(out_dir: Path) -> Path:
    fixture = build_demo_fixture("backend-feature-workflow")
    artifacts = fixture.artifacts
    proof = build_proof(artifacts)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "README.md").write_text(_readme(), encoding="utf-8")
    (out_dir / "install.md").write_text(_install(), encoding="utf-8")
    (out_dir / "privacy.md").write_text(_privacy(), encoding="utf-8")
    (out_dir / "quickstart.md").write_text(_quickstart(), encoding="utf-8")
    (out_dir / "sample-workgraph-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")
    try:
        playbook_yaml = compile_playbook(artifacts).to_yaml()
    except Exception:
        playbook_yaml = "# Sample playbook unavailable for this scenario.\n"
    (out_dir / "sample-playbook.yaml").write_text(playbook_yaml, encoding="utf-8")
    (out_dir / "sample-pr-comment.md").write_text(
        render_pr_comment(artifacts, proof), encoding="utf-8")
    (out_dir / "sample-email.md").write_text(_email(), encoding="utf-8")
    (out_dir / "feedback-form.md").write_text(_feedback(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_demo_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_demo_10min(), encoding="utf-8")
    return out_dir


def pilot_report_html(out_dir: Path) -> str:
    files = "".join(f"<li>{name}</li>" for name in PILOT_FILES)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>WorkGraph pilot package</title></head><body>"
        "<h1>WorkGraph pilot package</h1>"
        f"<p>Generated at <code>{out_dir}</code>.</p><ul>{files}</ul>"
        "<p><em>Sample data is synthetic and local. No traction or customer claims.</em></p>"
        "</body></html>\n"
    )


def _readme() -> str:
    return (
        "# CodeTrials WorkGraph — pilot package\n\n"
        "Everything here is **local-first and privacy-safe**. Sample data is synthetic; there are "
        "no traction, customer, or revenue claims.\n\n"
        "CodeTrials turns a high-level requirement into a verified, policy-governed multi-agent "
        "execution graph — with human approvals, guardrails, verification, integration safety, a "
        "release gate, and signed evidence.\n\nSee `quickstart.md` to run it locally.\n"
    )


def _install() -> str:
    return (
        "# Install\n\n```bash\nuv sync --all-groups\nuv run codetrials workgraph --help\n```\n\n"
        "Everything runs locally in fixture mode; real-agent execution is confirm-gated.\n"
    )


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "Public artifacts contain only requirement/node/task/agent categories, risk/complexity/"
        "cost/review buckets, guardrail profiles, approval categories, verification/integration/"
        "release decision buckets, reason codes, hashes, and signatures. They never contain "
        "source, diffs, logs, prompts, paths, repo names, secrets, issue/PR text, or individual "
        "engineer metrics. Local detail is referenced by opaque hashes.\n"
    )


def _quickstart() -> str:
    return (
        "# Quickstart\n\n```bash\n"
        "codetrials workgraph init\n"
        "codetrials workgraph requirement create --from-file "
        "fixtures/workgraph/requirements/billing-limits.md\n"
        "codetrials workgraph impact analyze --requirement "
        ".codetrials/workgraph/latest/requirement.json\n"
        "codetrials workgraph compile --requirement "
        ".codetrials/workgraph/latest/requirement.json --impact "
        ".codetrials/workgraph/latest/impact-analysis.json\n"
        "codetrials workgraph simulate latest && codetrials workgraph route latest\n"
        "codetrials workgraph run latest --mode fixture\n"
        "codetrials workgraph verify latest && codetrials workgraph integrate latest\n"
        "codetrials workgraph release-gate latest\n"
        "codetrials workgraph proof latest\n"
        "codetrials workgraph proof verify .codetrials/workgraph/latest/workgraph-proof.json\n"
        "```\n"
    )


def _email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Safely delegate whole workflows to AI agents\n\n"
        "Hi <name>,\n\n"
        "We built a local-first orchestrator that turns a requirement into a verified, "
        "policy-governed multi-agent execution graph — preserving human approvals, guardrails, "
        "verification, and audit evidence, with no auto-merge or auto-deploy. Would a 15-minute "
        "walkthrough on a safe fixture be useful?\n\nThanks,\n<you>\n"
    )


def _feedback() -> str:
    return (
        "# Feedback form\n\n"
        "1. Did the WorkGraph decomposition match how you'd break down the work?\n"
        "2. Were the routing and guardrail choices sensible?\n"
        "3. Was the human-approval boundary for sensitive nodes clear?\n"
        "4. Was the release gate useful?\n"
        "5. Would you reuse the compiled playbook?\n"
    )


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "Compile a requirement into a graph, run it in fixture mode, verify nodes, and verify the "
        "signed proof.\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full flow and the `/app/workgraph/*` dashboard, then generate the report and "
        "compile a reusable playbook.\n"
    )
