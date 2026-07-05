"""Enterprise pilot package (v2.3).

Generates a buyer-ready pilot package: docs, sample artifacts (GitHub App manifest, policy, report,
audit log, proof), a buyer one-pager, a security-review FAQ, and demo scripts. Everything is derived
from the deterministic demo fixture — no fake customers, revenue, usage, or compliance claims, no
private data. Local-first and public-safe.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.demo_fixture import build_demo_fixture
from codetrials.enterprise.github_app import build_manifest
from codetrials.enterprise.policy import profile_policy, render_policy
from codetrials.enterprise.report import build_report_data, render_html

PILOT_FILES: tuple[str, ...] = (
    "README.md",
    "install.md",
    "privacy.md",
    "quickstart.md",
    "architecture.md",
    "deployment-options.md",
    "sample-github-app-manifest.json",
    "sample-enterprise-policy.yaml",
    "sample-report.html",
    "sample-audit-log.jsonl",
    "sample-proof.json",
    "sample-email.md",
    "buyer-one-pager.md",
    "security-review-faq.md",
    "feedback-form.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
)


def _readme() -> str:
    return (
        "# CodeTrials Enterprise Agent Security Gateway — pilot package\n\n"
        "A local-first, self-hostable security gateway for AI agents on GitHub + MCP + CI.\n\n"
        "This package lets a security/platform team evaluate CodeTrials against fixtures without "
        "exposing any private code, logs, prompts, or secrets.\n\n"
        "See `quickstart.md` to run the full loop in minutes, `security-review-faq.md` for a "
        "security review, and `buyer-one-pager.md` for the summary.\n"
    )


def _install() -> str:
    return (
        "# Install\n\n"
        "```bash\n"
        "uv sync --all-groups\n"
        "uv run codetrials enterprise init\n"
        "uv run codetrials enterprise doctor\n"
        "```\n\n"
        "Then generate a deployment bundle:\n\n"
        "```bash\n"
        "uv run codetrials enterprise deploy bundle --target docker-compose --out deploy/compose/\n"
        "```\n"
    )


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "Public artifacts contain only: org/repo buckets, agent/tool/server/integration "
        "categories, credential-scope and permission categories, data labels, risk buckets, "
        "policy/gateway decisions, audit-event categories, reason codes, artifact hashes, proof "
        "signatures, redacted summaries, and confidence buckets.\n\n"
        "They never contain: source code, diffs, logs, traces, prompts, Slack/Jira/Linear/PR/issue "
        "text, file paths, repo names, company names, usernames, emails, secret values, session "
        "tokens, customer data, production URLs, or individual rankings.\n"
    )


def _quickstart() -> str:
    return (
        "# Quickstart\n\n"
        "```bash\n"
        "uv run codetrials enterprise init\n"
        "uv run codetrials integrations github ingest-fixture "
        "--from fixtures/enterprise/github/org-events.json --out gh.json\n"
        "uv run codetrials integrations mcp discover "
        "--from-fixture fixtures/enterprise/mcp/servers.json --out mcp.json\n"
        "uv run codetrials enterprise policy init --profile github-mcp-ci --out policy.yaml\n"
        "uv run codetrials enterprise evaluate-events --mcp-inventory mcp.json "
        "--policy policy.yaml --out eval.json\n"
        "uv run codetrials enterprise audit-log build --out audit.jsonl\n"
        "uv run codetrials enterprise proof latest --out proof.json\n"
        "uv run codetrials enterprise report --out report.html\n"
        "```\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "CodeTrials Enterprise wraps the Agent Access Gateway. GitHub/MCP/CI/secrets events are "
        "normalized into the Gateway call model and evaluated by the Gateway policy engine using an "
        "enterprise policy profile. Outcomes are recorded in a hash-chained audit log and bound "
        "into a signed enterprise proof. It reuses proof signing, redaction, and evidence from the "
        "Gateway — it is not a new subsystem.\n"
    )


def _deployment_options() -> str:
    return (
        "# Deployment options\n\n"
        "- **docker-compose**: single-host, `codetrials enterprise deploy bundle "
        "--target docker-compose`.\n"
        "- **helm**: Kubernetes, `codetrials enterprise deploy bundle --target helm`.\n"
        "- **local CLI**: run everything locally with no server.\n\n"
        "All options are self-hosted and local-first. There is no hosted SaaS in this release.\n"
    )


def _sample_email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Governing AI coding agents on our GitHub + MCP stack\n\n"
        "Hi <name>,\n\n"
        "We're piloting CodeTrials — a self-hosted security gateway for AI coding agents. It "
        "connects to GitHub and MCP tool servers, enforces a least-privilege access policy, blocks "
        "unsafe tool calls (e.g. secret-like data to a network tool), and produces a signed audit "
        "trail — without exposing our source or secrets.\n\n"
        "Could we set up a 30-minute pilot review?\n\n"
        "Thanks,\n<your name>\n"
    )


def _buyer_one_pager() -> str:
    return (
        "# CodeTrials Enterprise Agent Security Gateway — one-pager\n\n"
        "**Problem:** AI coding agents now touch real repos, tools, CI, and secrets. Teams lack a "
        "way to govern that access and prove it is safe.\n\n"
        "**Product:** A self-hosted gateway that registers agent identities, enforces access "
        "policy, brokers scoped credentials, blocks unsafe tool/data flows, and generates a signed "
        "audit trail for security and platform teams.\n\n"
        "**Wedge:** AI coding-agent security for GitHub + MCP + CI.\n\n"
        "**Why now:** Agents are wired into developer systems faster than governance exists.\n\n"
        "**Proof:** Deterministic, fixture-based evaluation with signed, privacy-safe evidence: no "
        "source, logs, prompts, or secrets leave the environment.\n\n"
        "_No fake customers, revenue, usage, or compliance certifications are claimed._\n"
    )


def _security_review_faq() -> str:
    return (
        "# Security review FAQ\n\n"
        "**Does CodeTrials need our source code?** No. It works from event metadata and produces "
        "buckets, categories, hashes, and signatures.\n\n"
        "**Does it store secrets?** No. The secrets broker is fixture-only, storing lease hashes, "
        "never secret values.\n\n"
        "**Does it make network calls?** No live external calls in evaluation or tests; adapters "
        "are fixture-first and the MCP proxy is fixture-only.\n\n"
        "**Is it hosted?** No. It is local-first and self-hostable (docker-compose or helm).\n\n"
        "**Can it auto-merge PRs or auto-deploy?** No. Blocking, quarantine, kill, and credential "
        "revocation are confirm-gated.\n\n"
        "**Is it SOC 2 certified?** No such claim is made. This is a security tool, not a "
        "certification.\n"
    )


def _feedback_form() -> str:
    return (
        "# Pilot feedback form\n\n"
        "1. Which integration mattered most (GitHub / MCP / CI / secrets)?\n"
        "2. Was the default `github-mcp-ci` policy too strict, too loose, or right?\n"
        "3. Did the blocked-action and audit evidence give you what a security review needs?\n"
        "4. What would you need to move from pilot to production?\n"
        "5. Deployment target you would use (docker-compose / helm / other)?\n"
    )


def _demo_script(minutes: int) -> str:
    if minutes == 3:
        return (
            "# 3-minute demo\n\n"
            "1. `enterprise init` and `enterprise doctor`.\n"
            "2. `integrations mcp discover` — show unsigned/unauthenticated tools flagged.\n"
            "3. `enterprise evaluate-events` — show the secret-to-network flow blocked.\n"
            "4. `enterprise proof latest` + `enterprise proof verify` — show signed evidence.\n"
        )
    return (
        "# 10-minute demo\n\n"
        "1. Deployment bundles (docker-compose + helm).\n"
        "2. GitHub App least-privilege manifest and event ingestion.\n"
        "3. MCP discovery, risk flags, and call evaluation.\n"
        "4. CI adapter: agent-triggered deploy and suspicious workflow edit.\n"
        "5. Secrets broker policy and fixture leases (no secret values).\n"
        "6. Enterprise inventory and policy profiles (observe vs enforce).\n"
        "7. Evaluate events — block the secret-to-network flow.\n"
        "8. Audit log build + verify (tamper-evident hash chain).\n"
        "9. Enterprise proof + verify.\n"
        "10. Buyer report and pilot package.\n"
    )


def build_pilot_package(out_dir: Path) -> Path:
    """Generate the pilot package under ``out_dir`` and return it."""
    fixture = build_demo_fixture("ai-agent-github-mcp-risk")
    out_dir.mkdir(parents=True, exist_ok=True)

    report_data = build_report_data({
        "enterprise-inventory.json": fixture["enterprise_inventory"],
        "evaluation.json": fixture["evaluation"],
        "mcp-inventory.json": fixture["mcp_inventory"],
        "enterprise-proof.json": fixture["proof"],
        "audit-log.jsonl": fixture["audit_log"],
    })

    contents: dict[str, str] = {
        "README.md": _readme(),
        "install.md": _install(),
        "privacy.md": _privacy(),
        "quickstart.md": _quickstart(),
        "architecture.md": _architecture(),
        "deployment-options.md": _deployment_options(),
        "sample-github-app-manifest.json": json.dumps(build_manifest(), indent=2) + "\n",
        "sample-enterprise-policy.yaml": render_policy(profile_policy("github-mcp-ci")),
        "sample-report.html": render_html(report_data),
        "sample-audit-log.jsonl": str(fixture["audit_log"]),
        "sample-proof.json": json.dumps(fixture["proof"], indent=2) + "\n",
        "sample-email.md": _sample_email(),
        "buyer-one-pager.md": _buyer_one_pager(),
        "security-review-faq.md": _security_review_faq(),
        "feedback-form.md": _feedback_form(),
        "demo-script-3min.md": _demo_script(3),
        "demo-script-10min.md": _demo_script(10),
    }
    for name, text in contents.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    return out_dir


def build_pilot_report(fixture_scenario: str = "ai-agent-github-mcp-risk") -> str:
    """Render a pilot report HTML from a demo fixture."""
    fixture = build_demo_fixture(fixture_scenario)
    report_data = build_report_data({
        "enterprise-inventory.json": fixture["enterprise_inventory"],
        "evaluation.json": fixture["evaluation"],
        "mcp-inventory.json": fixture["mcp_inventory"],
        "enterprise-proof.json": fixture["proof"],
        "audit-log.jsonl": fixture["audit_log"],
    })
    return render_html(report_data)
