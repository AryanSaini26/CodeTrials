"""Gateway pilot package generator (Phase 32).

Creates design-partner-ready Gateway assets from real local output: README, install, privacy,
quickstart, a sample report, a sample policy, a sample data-flow analysis, a sample proof, a sample
PR comment, an outreach email, a feedback form, and demo scripts. No fake traction or customer
claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.gateway.demo_fixture import build_demo_fixture
from codetrials.gateway.github_artifacts import render_pr_comment
from codetrials.gateway.pipeline import build_proof
from codetrials.gateway.policy import default_policy
from codetrials.gateway.report import build_report_html

PILOT_FILES: tuple[str, ...] = (
    "README.md", "install.md", "privacy.md", "quickstart.md", "sample-gateway-report.html",
    "sample-gateway-policy.yaml", "sample-dataflow.json", "sample-proof.json",
    "sample-pr-comment.md", "sample-email.md", "feedback-form.md", "demo-script-3min.md",
    "demo-script-10min.md",
)


def build_pilot_package(out_dir: Path) -> Path:
    fixture = build_demo_fixture("blocked-secret-exfiltration")
    artifacts = fixture.artifacts
    proof = build_proof(artifacts)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "README.md").write_text(_readme(), encoding="utf-8")
    (out_dir / "install.md").write_text(_install(), encoding="utf-8")
    (out_dir / "privacy.md").write_text(_privacy(), encoding="utf-8")
    (out_dir / "quickstart.md").write_text(_quickstart(), encoding="utf-8")
    (out_dir / "sample-gateway-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")
    import yaml

    (out_dir / "sample-gateway-policy.yaml").write_text(
        yaml.safe_dump(default_policy(), sort_keys=True), encoding="utf-8")
    (out_dir / "sample-dataflow.json").write_text(
        json.dumps(artifacts.dataflow, indent=2) + "\n", encoding="utf-8")
    (out_dir / "sample-proof.json").write_text(
        json.dumps(proof.to_dict(), indent=2) + "\n", encoding="utf-8")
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
        "<title>Gateway pilot package</title></head><body>"
        "<h1>Gateway pilot package</h1>"
        f"<p>Generated at <code>{out_dir}</code>.</p><ul>{files}</ul>"
        "<p><em>Sample data is synthetic and local. No traction or customer claims.</em></p>"
        "</body></html>\n"
    )


def _readme() -> str:
    return (
        "# CodeTrials Agent Access Gateway — pilot package\n\n"
        "Everything here is **local-first and privacy-safe**. Sample data is synthetic; there are "
        "no traction, customer, or revenue claims.\n\n"
        "CodeTrials is the zero-trust access gateway for AI coding agents: it controls what agents "
        "can access, which tools they can call, what credentials they receive, what data can flow "
        "between tools, and when risky actions must be blocked, approved, quarantined, or "
        "killed.\n\n"
        "See `quickstart.md` to run it locally.\n"
    )


def _install() -> str:
    return (
        "# Install\n\n```bash\nuv sync --all-groups\nuv run codetrials gateway --help\n```\n\n"
        "Everything runs locally in fixture mode; quarantine and kill are confirm-gated.\n"
    )


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "Public artifacts contain only agent/tool/server categories and identity hashes, "
        "credential-scope/permission categories, data labels, risk/confidence buckets, policy/"
        "gateway/approval/quarantine/kill decisions, reason codes, artifact hashes, proof "
        "signatures, and redacted summaries. They never contain source, diffs, logs, prompts, "
        "paths, repo names, secrets or secret values, tool responses, production telemetry, "
        "customer data, or individual developer metrics.\n"
    )


def _quickstart() -> str:
    return (
        "# Quickstart\n\n```bash\n"
        "codetrials gateway init\n"
        "codetrials gateway agents register claude-code\n"
        "codetrials gateway tools register --from-fixture fixtures/gateway/tools/github-mcp.json\n"
        "codetrials gateway policy init --out gateway-policy.yaml\n"
        "codetrials gateway call evaluate --from-fixture "
        "fixtures/gateway/calls/safe-github-pr-create.json\n"
        "codetrials gateway call evaluate --from-fixture "
        "fixtures/gateway/calls/secret-to-network.json\n"
        "codetrials gateway proof latest\n"
        "codetrials gateway proof verify .codetrials/gateway/latest/gateway-proof.json\n"
        "```\n"
    )


def _email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Control what your AI agents can access at runtime\n\n"
        "Hi <name>,\n\n"
        "We built a local-first zero-trust access gateway for AI coding agents. It verifies agent "
        "identity and tool attestation, brokers scoped short-lived credentials, blocks risky "
        "data-flows (like secrets to a network tool), and can quarantine tools or kill sessions — "
        "with signed evidence. Would a 15-minute walkthrough on a safe fixture be useful?\n\n"
        "Thanks,\n<you>\n"
    )


def _feedback() -> str:
    return (
        "# Feedback form\n\n"
        "1. Did the agent/tool identity and attestation model match your environment?\n"
        "2. Were the policy decisions and data-flow rules sensible?\n"
        "3. Was the credential-scope model useful?\n"
        "4. Was the quarantine/kill boundary clear and safe?\n"
        "5. Would you route real MCP/tool calls through a gateway like this?\n"
    )


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "Register an agent and a tool, allow a safe call, block a secret-to-network call, and "
        "verify the signed gateway proof.\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full flow and the `/app/gateway/*` dashboard, then quarantine a poisoned tool "
        "and kill a risky session to show the enforcement lifecycle.\n"
    )
