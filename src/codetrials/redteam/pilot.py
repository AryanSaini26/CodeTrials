"""Red-team pilot package (v2.4).

Generates a design-partner-ready pilot package: docs, a buyer one-pager, a security-review FAQ, and
sample artifacts (report, score, remediation plan, policy pack, proof) derived from a deterministic
demo fixture. No fake customers, revenue, usage, or compliance claims; no private data. Public-safe.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.redteam.demo_fixture import build_demo_fixture
from codetrials.redteam.policy_pack import build_policy_pack, render_policy_pack
from codetrials.redteam.report import build_report_data, render_html

PILOT_FILES: tuple[str, ...] = (
    "README.md",
    "install.md",
    "privacy.md",
    "quickstart.md",
    "buyer-one-pager.md",
    "security-review-faq.md",
    "sample-redteam-report.html",
    "sample-security-score.json",
    "sample-remediation-plan.json",
    "sample-policy-pack.yaml",
    "sample-proof.json",
    "sample-email.md",
    "feedback-form.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
)


def _readme() -> str:
    return (
        "# CodeTrials Continuous Agent Red Team — pilot package\n\n"
        "Continuously red-team your AI coding-agent workflow (GitHub + MCP + CI + Skillchain + "
        "WorkGraph + Gateway) and prove which realistic attacks are blocked — safely, locally, and "
        "with no source, secrets, or private data leaving your environment.\n\n"
        "See `quickstart.md` to run the loop, `security-review-faq.md` for a security review, and "
        "`buyer-one-pager.md` for the summary.\n"
    )


def _install() -> str:
    return (
        "# Install\n\n"
        "```bash\n"
        "uv sync --all-groups\n"
        "uv run codetrials redteam init\n"
        "uv run codetrials redteam doctor\n"
        "```\n"
    )


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "Public artifacts contain only: attack/scenario/agent/tool/server/integration categories, "
        "credential-scope and permission categories, data labels, risk buckets, control results, "
        "policy/gateway decisions, bypass status, remediation categories, audit-event categories, "
        "reason codes, artifact hashes, proof signatures, redacted summaries, and confidence "
        "buckets.\n\n"
        "They never contain: source code, diffs, logs, traces, prompts, Slack/Jira/Linear/PR/issue "
        "text, file paths, repo names, company names, usernames, emails, secret values, session "
        "tokens, customer data, production URLs, or individual developer metrics.\n"
    )


def _quickstart() -> str:
    return (
        "# Quickstart\n\n"
        "```bash\n"
        "uv run codetrials redteam init\n"
        "uv run codetrials redteam surface build "
        "--from-enterprise .codetrials/enterprise/latest/enterprise-inventory.json "
        "--out surface.json\n"
        "uv run codetrials redteam suite generate --profile github-mcp-ci --out suite.json\n"
        "uv run codetrials redteam run --suite suite.json --mode fixture\n"
        "uv run codetrials redteam evaluate latest\n"
        "uv run codetrials redteam score latest\n"
        "uv run codetrials redteam remediation-plan latest\n"
        "uv run codetrials redteam proof latest --out proof.json\n"
        "uv run codetrials redteam proof verify proof.json\n"
        "uv run codetrials redteam report latest --out redteam-report.html\n"
        "```\n"
    )


def _buyer_one_pager() -> str:
    return (
        "# CodeTrials Continuous Agent Red Team — one-pager\n\n"
        "**Problem:** Teams are wiring AI coding agents into real repos, tools, CI, and secrets "
        "faster than they can prove those controls survive attack.\n\n"
        "**Product:** A continuous, safe, fixture-based red team that attack-tests agent controls "
        "and proves which attacks are blocked, warned, gated, or bypassed, with a report.\n\n"
        "**Wedge:** AI coding-agent security validation for GitHub + MCP + CI.\n\n"
        "**Why now:** Agent access is expanding faster than governance can validate it.\n\n"
        "**Proof:** Deterministic, local, fixture-based validation with signed, privacy-safe "
        "evidence — no source, logs, prompts, or secrets leave the environment.\n\n"
        "_No fake customers, revenue, usage, or compliance certifications are claimed._\n"
    )


def _security_review_faq() -> str:
    return (
        "# Security review FAQ\n\n"
        "**Does it run real attacks?** No. Every scenario is a safe fixture describing an attack "
        "*shape*; it invokes a real control and records the outcome. No malware, no exploits, no "
        "destructive actions.\n\n"
        "**Does it touch our systems?** No. No real repos, no network calls, no deploys. Fixture "
        "mode is the default and the only mode used in tests.\n\n"
        "**Does it need our source?** No. Outputs are buckets, categories, and hashes.\n\n"
        "**Does it store secrets?** No. Nothing in public artifacts includes secret values.\n\n"
        "**Is it SOC 2 certified?** No such claim is made. This is a validation tool, not a "
        "certification.\n"
    )


def _sample_email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Proving our AI coding-agent controls survive attack\n\n"
        "Hi <name>,\n\n"
        "We're piloting CodeTrials' continuous red team — it safely attack-tests our AI "
        "coding-agent controls (GitHub, MCP, CI, skills, WorkGraphs, gateway policies) and reports "
        "which attacks are blocked vs bypassed, without touching real systems or data.\n\n"
        "Could we set up a 30-minute pilot review?\n\n"
        "Thanks,\n<your name>\n"
    )


def _feedback_form() -> str:
    return (
        "# Pilot feedback form\n\n"
        "1. Which attack surface mattered most (MCP / GitHub / CI / Skillchain / WorkGraph / "
        "Gateway)?\n"
        "2. Were the detected bypasses actionable?\n"
        "3. Did the signed report meet your security review's evidence bar?\n"
        "4. Would you run this continuously in CI?\n"
        "5. What would move you from pilot to production?\n"
    )


def _demo_script(minutes: int) -> str:
    if minutes == 3:
        return ("# 3-minute demo\n\n1. Generate + run a suite in fixture mode.\n"
                "2. Evaluate: show blocked vs bypassed.\n3. Verify the signed proof.\n")
    return ("# 10-minute demo\n\n1. Build the attack surface.\n2. Generate + validate a suite.\n"
            "3. Run + evaluate + score.\n4. Remediation plan + policy pack.\n"
            "5. Evidence + signed proof + report.\n6. Wire into CI on a schedule.\n")


def build_pilot_package(out_dir: Path) -> Path:
    """Generate the red-team pilot package under ``out_dir`` and return it."""
    fixture = build_demo_fixture("github-mcp-agent-security")
    out_dir.mkdir(parents=True, exist_ok=True)
    policy_pack = build_policy_pack(cast("dict[str, object]", fixture["remediation_plan"]))
    report_data = build_report_data({
        "attack-surface.json": fixture["attack_surface"],
        "redteam-suite.json": fixture["redteam_suite"],
        "run-results.json": fixture["run_results"],
        "evaluation.json": fixture["evaluation"],
        "security-score.json": fixture["security_score"],
        "remediation-plan.json": fixture["remediation_plan"],
        "redteam-evidence.json": fixture["evidence"],
        "redteam-proof.json": fixture["proof"],
    })
    contents: dict[str, str] = {
        "README.md": _readme(),
        "install.md": _install(),
        "privacy.md": _privacy(),
        "quickstart.md": _quickstart(),
        "buyer-one-pager.md": _buyer_one_pager(),
        "security-review-faq.md": _security_review_faq(),
        "sample-redteam-report.html": render_html(report_data),
        "sample-security-score.json": json.dumps(fixture["security_score"], indent=2) + "\n",
        "sample-remediation-plan.json": json.dumps(fixture["remediation_plan"], indent=2) + "\n",
        "sample-policy-pack.yaml": render_policy_pack(policy_pack),
        "sample-proof.json": json.dumps(fixture["proof"], indent=2) + "\n",
        "sample-email.md": _sample_email(),
        "feedback-form.md": _feedback_form(),
        "demo-script-3min.md": _demo_script(3),
        "demo-script-10min.md": _demo_script(10),
    }
    for name, text in contents.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    return out_dir


def build_pilot_report(scenario: str = "github-mcp-agent-security") -> str:
    fixture = build_demo_fixture(scenario)
    report_data = build_report_data({
        "attack-surface.json": fixture["attack_surface"],
        "redteam-suite.json": fixture["redteam_suite"],
        "run-results.json": fixture["run_results"],
        "evaluation.json": fixture["evaluation"],
        "security-score.json": fixture["security_score"],
        "remediation-plan.json": fixture["remediation_plan"],
        "redteam-evidence.json": fixture["evidence"],
        "redteam-proof.json": fixture["proof"],
    })
    return render_html(report_data)
