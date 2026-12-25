"""Rollout pilot package generator.

Creates design-partner-ready rollout assets from real local output: README, install, privacy,
quickstart, a sample report/executive-summary/delegation-matrix, a sample FinOps policy, an outreach
email, a feedback form, and demo scripts. No fake traction or customer claims.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.rollout.delegation import build_delegation_matrix, delegation_report_html
from codetrials.rollout.demo_fixture import build_demo_fixture
from codetrials.rollout.finops import default_finops_policy, finops_policy_to_yaml
from codetrials.rollout.pipeline import build_proof, run_pipeline
from codetrials.rollout.report import build_executive_summary_markdown, build_report_html

PILOT_FILES: tuple[str, ...] = (
    "README.md", "install.md", "privacy.md", "quickstart.md", "sample-rollout-report.html",
    "sample-executive-summary.md", "sample-delegation-matrix.html", "sample-finops-policy.yaml",
    "sample-email.md", "feedback-form.md", "demo-script-3min.md", "demo-script-10min.md",
)


def build_pilot_package(out_dir: Path) -> Path:
    evidence = build_demo_fixture("healthy-agent-rollout").evidence
    artifacts = run_pipeline(evidence)
    proof = build_proof(artifacts)
    matrix = build_delegation_matrix(evidence)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "README.md").write_text(_readme(), encoding="utf-8")
    (out_dir / "install.md").write_text(_install(), encoding="utf-8")
    (out_dir / "privacy.md").write_text(_privacy(), encoding="utf-8")
    (out_dir / "quickstart.md").write_text(_quickstart(), encoding="utf-8")
    (out_dir / "sample-rollout-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")
    (out_dir / "sample-executive-summary.md").write_text(
        build_executive_summary_markdown(artifacts, proof), encoding="utf-8")
    (out_dir / "sample-delegation-matrix.html").write_text(
        delegation_report_html(matrix), encoding="utf-8")
    (out_dir / "sample-finops-policy.yaml").write_text(
        finops_policy_to_yaml(default_finops_policy()), encoding="utf-8")
    (out_dir / "sample-email.md").write_text(_email(), encoding="utf-8")
    (out_dir / "feedback-form.md").write_text(_feedback(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_demo_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_demo_10min(), encoding="utf-8")
    return out_dir


def pilot_report_html(out_dir: Path) -> str:
    files = "".join(f"<li>{name}</li>" for name in PILOT_FILES)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Rollout pilot package</title></head><body>"
        "<h1>Rollout pilot package</h1>"
        f"<p>Generated at <code>{out_dir}</code>.</p><ul>{files}</ul>"
        "<p><em>Sample data is synthetic and local. No traction or customer claims.</em></p>"
        "</body></html>\n"
    )


def _readme() -> str:
    return (
        "# CodeTrials AgentOps Rollout Intelligence — pilot package\n\n"
        "Everything here is **local-first and privacy-safe**. Sample data is synthetic; there are "
        "no traction, customer, or revenue claims.\n\n"
        "CodeTrials helps engineering leaders roll out AI coding agents safely by measuring "
        "adoption, retention, cost, output proxies, risk, review burden, and policy compliance "
        "across repos, teams, agents, and task types — using buckets only.\n\n"
        "See `quickstart.md` to run it on your own AgentOps evidence.\n"
    )


def _install() -> str:
    return (
        "# Install\n\n```bash\nuv sync --all-groups\nuv run codetrials rollout --help\n```\n\n"
        "No external services are required; everything runs locally over your existing "
        "`.codetrials/agentops/` evidence and safe fixtures.\n"
    )


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "Public artifacts contain only buckets, categories, decisions, reason codes, hashes, and "
        "signatures. They never contain source, diffs, logs, traces, prompts, repo names, "
        "usernames, emails, secrets, PR/issue text, or private incident notes. No individual "
        "engineer is ranked, and no individual-level dashboard is produced. Team and repo "
        "identifiers are hashed or bucketed.\n"
    )


def _quickstart() -> str:
    return (
        "# Quickstart\n\n```bash\n"
        "codetrials rollout init\n"
        "codetrials rollout collect --from-agentops .codetrials/agentops/\n"
        "codetrials rollout census build\n"
        "codetrials rollout adoption && codetrials rollout retention\n"
        "codetrials rollout cost && codetrials rollout value && codetrials rollout risk\n"
        "codetrials rollout portfolio recommend\n"
        "codetrials rollout report --out rollout-report.html\n"
        "codetrials rollout proof latest\n"
        "codetrials rollout proof verify .codetrials/rollout/latest/rollout-proof.json\n```\n"
    )


def _email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Safe AI-agent rollout, measured\n\n"
        "Hi <name>,\n\n"
        "We built a local-first tool that tells engineering leaders which AI coding agents are "
        "worth expanding, where they're risky, and what controls to enforce — using aggregate "
        "buckets only, no individual tracking. Would a 15-minute walkthrough on your own evidence "
        "be useful?\n\nThanks,\n<you>\n"
    )


def _feedback() -> str:
    return (
        "# Feedback form\n\n"
        "1. Did the rollout report answer 'which agents should we expand or restrict'?\n"
        "2. Were the risk and governance-gap findings actionable?\n"
        "3. Was the privacy posture (aggregate-only, no individual ranking) clear?\n"
        "4. What evidence source was missing?\n"
        "5. Would you run this monthly?\n"
    )


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "Collect evidence, build the census, show adoption and risk, run the portfolio "
        "recommendation, and verify the signed proof.\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full pipeline and the `/app/rollout/*` dashboard, then generate the executive "
        "report and policy-update plan.\n"
    )
