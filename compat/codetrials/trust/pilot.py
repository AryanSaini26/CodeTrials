"""Trust Center pilot package (Phase 34).

Generates a design-partner-ready Trust Center package: buyer one-pager, security-review FAQ,
quickstart, privacy notes, and sample artifacts. No fake traction or customer claims; no
compliance/certification claims. All samples are local/fixture data.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.trust.audit_package import generate_audit_package
from codetrials.trust.demo_fixture import build_demo_fixture
from codetrials.trust.report import render_html as render_report_html
from codetrials.trust.roadmap import render_roadmap_html

PILOT_FILES: tuple[str, ...] = (
    "README.md",
    "install.md",
    "privacy.md",
    "quickstart.md",
    "buyer-one-pager.md",
    "security-review-faq.md",
    "sample-agent-trust-report.html",
    "sample-trust-center.html",
    "sample-questionnaire-answers.md",
    "sample-gap-analysis.json",
    "sample-governance-roadmap.html",
    "sample-trust-proof.json",
    "sample-email.md",
    "feedback-form.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
)


def build_pilot_package(out_dir: Path, scenario: str = "ai-agent-governance-review") -> Path:
    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)

    writes: dict[str, str] = {
        "README.md": _readme(),
        "install.md": _install(),
        "privacy.md": _privacy(),
        "quickstart.md": _quickstart(),
        "buyer-one-pager.md": _buyer_one_pager(),
        "security-review-faq.md": _security_faq(),
        "sample-agent-trust-report.html": render_report_html(
            fixture["report"]),  # type: ignore[arg-type]
        "sample-trust-center.html": str(fixture["center_html"]),
        "sample-questionnaire-answers.md": str(fixture["answers_md"]),
        "sample-gap-analysis.json": json.dumps(fixture["gaps"], indent=2, sort_keys=True) + "\n",
        "sample-governance-roadmap.html": render_roadmap_html(
            fixture["roadmap"]),  # type: ignore[arg-type]
        "sample-trust-proof.json": json.dumps(fixture["proof"], indent=2, sort_keys=True) + "\n",
        "sample-email.md": _sample_email(),
        "feedback-form.md": _feedback_form(),
        "demo-script-3min.md": _demo_script_3min(),
        "demo-script-10min.md": _demo_script_10min(),
    }
    for name, text in writes.items():
        (out_dir / name).write_text(text, encoding="utf-8")

    generate_audit_package({
        "evidence-index.json": fixture["evidence_index"],
        "governance-inventory.json": fixture["inventory"],
        "control-evaluation.json": fixture["evaluation"],
        "framework-map.json": fixture["framework_map"],
        "trust-score.json": fixture["score"],
        "gap-analysis.json": fixture["gaps"],
        "questionnaire-answers.md": fixture["answers_md"],
        "trust-proof.json": fixture["proof"],
    }, out_dir / "sample-audit-package")
    return out_dir


def build_pilot_report(out_path: Path, scenario: str = "ai-agent-governance-review") -> Path:
    fixture = build_demo_fixture(scenario)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        render_report_html(fixture["report"]), encoding="utf-8")  # type: ignore[arg-type]
    return out_path


def _readme() -> str:
    return (
        "# CodeTrials Agent Trust Center — pilot package\n\n"
        "AI coding-agent governance evidence for security reviews, customer trust, and compliance "
        "readiness. This pilot package contains a buyer one-pager, a security-review FAQ, a "
        "quickstart, and sample artifacts (all local/fixture data). Not a certification, audit, or "
        "compliance claim.\n")


def _install() -> str:
    return (
        "# Install\n\n"
        "```bash\nuv sync --all-groups\nuv run codetrials trust --help\n```\n\n"
        "The Trust Center is local-first and evidence-backed; no external services are required.\n")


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
        "uv run codetrials trust init\n"
        "uv run codetrials trust evidence index\n"
        "uv run codetrials trust evidence freshness\n"
        "uv run codetrials trust inventory build\n"
        "uv run codetrials trust controls evaluate\n"
        "uv run codetrials trust frameworks map --framework iso-42001\n"
        "uv run codetrials trust score\n"
        "uv run codetrials trust gaps analyze\n"
        "uv run codetrials trust questionnaire generate --profile customer-security-review\n"
        "uv run codetrials trust questionnaire answer --out security-questionnaire.md\n"
        "uv run codetrials trust center generate --out trust-center.html\n"
        "uv run codetrials trust proof latest\n"
        "uv run codetrials trust report --out agent-trust-report.html\n"
        "```\n")


def _buyer_one_pager() -> str:
    return (
        "# CodeTrials Trust Center — buyer one-pager\n\n"
        "**Problem.** Companies rolling out AI coding agents must prove to security, legal, "
        "compliance, customers, and leadership that the rollout is governed — but the evidence is "
        "scattered across tools.\n\n"
        "**Solution.** CodeTrials Agent Trust Center indexes the evidence you already produce "
        "(gateway decisions, ADR detections, red-team results, audit logs, signed proofs), maps "
        "controls to AI-governance frameworks, scores trust posture, finds gaps, answers security "
        "questionnaires, and generates a customer-facing Trust Center with a verifiable proof.\n\n"
        "**Why now.** AI-agent adoption is outpacing AI governance. The Trust Center is the "
        "evidence-automation layer for AI coding agents.\n\n"
        "**Honesty.** Framework mappings are readiness signals, not certifications. Every claim is "
        "linked to an evidence hash and a verifiable proof.\n")


def _security_faq() -> str:
    return (
        "# Security review FAQ\n\n"
        "**Does the Trust Center claim compliance or certification?** No. It produces "
        "readiness/mapping artifacts and evidence packages — never ISO, SOC 2, EU AI Act, or "
        "auditor claims.\n\n"
        "**Does it make network calls?** No. It is local-first and deterministic; tests make no "
        "live network calls.\n\n"
        "**What data leaves my environment?** Nothing by default. Public artifacts contain only "
        "categories, buckets, hashes, reason codes, and signatures.\n\n"
        "**Can findings be verified independently?** Yes — every run produces a signed trust proof "
        "you can verify offline.\n")


def _sample_email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Governance evidence for your AI coding agents\n\n"
        "Hi <name>,\n\n"
        "Security reviews for AI coding agents are slow because the evidence is scattered. "
        "CodeTrials Trust Center automatically turns your existing agent-security controls, "
        "detections, red-team results, and signed proofs into governance evidence — with a "
        "customer-facing Trust Center and a verifiable proof. Would a 20-minute pilot walkthrough "
        "be useful?\n\n"
        "Thanks,\n<you>\n")


def _feedback_form() -> str:
    return (
        "# Pilot feedback\n\n"
        "- Which frameworks matter most to you (ISO 42001, NIST AI RMF, EU AI Act, SOC 2)?\n"
        "- Which questionnaire profiles are most useful?\n"
        "- Were the governance gaps and roadmap actionable?\n"
        "- What would block adoption?\n")


def _demo_script_3min() -> str:
    return (
        "# 3-minute pilot demo\n\n"
        "Index evidence -> evaluate controls -> map ISO 42001 -> score -> gaps -> signed proof.\n")


def _demo_script_10min() -> str:
    return (
        "# 10-minute pilot demo\n\n"
        "Walk the full Trust Center loop end to end, then answer a customer security questionnaire "
        "and verify the trust proof offline.\n")
