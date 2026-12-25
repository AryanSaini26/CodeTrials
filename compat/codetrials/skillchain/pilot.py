"""Skillchain pilot package generator (Phase 32).

Creates design-partner-ready Skillchain assets from real local output: README, install, privacy,
quickstart, a sample report, a sample manifest, a sample Skill-BOM, a sample policy, a sample
advisory, an outreach email, a feedback form, and demo scripts. No fake traction or customer claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.skillchain.advisory import create_advisory
from codetrials.skillchain.demo_fixture import build_demo_fixture
from codetrials.skillchain.pipeline import build_proof
from codetrials.skillchain.policy import default_policy
from codetrials.skillchain.report import build_report_html

PILOT_FILES: tuple[str, ...] = (
    "README.md", "install.md", "privacy.md", "quickstart.md", "sample-skillchain-report.html",
    "sample-package-manifest.json", "sample-skill-bom.json", "sample-policy.yaml",
    "sample-advisory.md", "sample-email.md", "feedback-form.md", "demo-script-3min.md",
    "demo-script-10min.md",
)


def build_pilot_package(out_dir: Path) -> Path:
    fixture = build_demo_fixture("verified-playbook-registry")
    artifacts = fixture.artifacts
    proof = build_proof(fixture.package, artifacts)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "README.md").write_text(_readme(), encoding="utf-8")
    (out_dir / "install.md").write_text(_install(), encoding="utf-8")
    (out_dir / "privacy.md").write_text(_privacy(), encoding="utf-8")
    (out_dir / "quickstart.md").write_text(_quickstart(), encoding="utf-8")
    (out_dir / "sample-skillchain-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")
    (out_dir / "sample-package-manifest.json").write_text(
        json.dumps(artifacts.manifest, indent=2) + "\n", encoding="utf-8")
    (out_dir / "sample-skill-bom.json").write_text(
        json.dumps(artifacts.sbom, indent=2) + "\n", encoding="utf-8")
    (out_dir / "sample-policy.yaml").write_text(_sample_policy(), encoding="utf-8")
    (out_dir / "sample-advisory.md").write_text(_sample_advisory(), encoding="utf-8")
    (out_dir / "sample-email.md").write_text(_email(), encoding="utf-8")
    (out_dir / "feedback-form.md").write_text(_feedback(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_demo_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_demo_10min(), encoding="utf-8")
    return out_dir


def pilot_report_html(out_dir: Path) -> str:
    files = "".join(f"<li>{name}</li>" for name in PILOT_FILES)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Skillchain pilot package</title></head><body>"
        "<h1>Skillchain pilot package</h1>"
        f"<p>Generated at <code>{out_dir}</code>.</p><ul>{files}</ul>"
        "<p><em>Sample data is synthetic and local. No traction or customer claims.</em></p>"
        "</body></html>\n"
    )


def _sample_policy() -> str:
    import yaml

    return yaml.safe_dump(default_policy(), sort_keys=True)


def _sample_advisory() -> str:
    advisory = create_advisory(package="billing-limits", reason="unsafe-permission",
                               recommended_action="approval_required")
    return (
        "# Sample advisory\n\n"
        f"- Package: {advisory.package_name}\n"
        f"- Version range: {advisory.version_range}\n"
        f"- Severity: {advisory.severity}\n"
        f"- Recommended action: {advisory.recommended_action}\n"
        f"- Status: {advisory.status}\n"
    )


def _readme() -> str:
    return (
        "# CodeTrials Skillchain — pilot package\n\n"
        "Everything here is **local-first and privacy-safe**. Sample data is synthetic; there are "
        "no traction, customer, or revenue claims.\n\n"
        "CodeTrials is the supply-chain security layer for AI-agent skills and WorkGraph "
        "playbooks: package, install, share, audit, update, revoke, and reuse them safely "
        "across repos and "
        "organizations — without blindly copying untrusted skill files.\n\nSee `quickstart.md`.\n"
    )


def _install() -> str:
    return (
        "# Install\n\n```bash\nuv sync --all-groups\nuv run codetrials skillchain --help\n```\n\n"
        "Everything runs locally; publish, install, update, and revoke are confirm-gated.\n"
    )


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "Public artifacts contain only package/skill/playbook/permission categories, risk/"
        "compatibility/confidence buckets, conformance/scan/install/advisory/revocation/signature "
        "statuses, reason codes, artifact hashes, proof signatures, and redacted summaries. They "
        "never contain source, diffs, logs, prompts, paths, repo names, secrets, issue/PR text, "
        "customer data, or individual developer metrics. Local detail is referenced by opaque "
        "hashes.\n"
    )


def _quickstart() -> str:
    return (
        "# Quickstart\n\n```bash\n"
        "codetrials skillchain init\n"
        "codetrials skillchain package create --from-playbook "
        ".codetrials/workgraph/latest/playbook.yaml --out package.ctskill\n"
        "codetrials skillchain conformance check package.ctskill\n"
        "codetrials skillchain scan package.ctskill\n"
        "codetrials skillchain sign package.ctskill --out signature.json\n"
        "codetrials skillchain verify package.ctskill --signature signature.json\n"
        "codetrials skillchain registry publish package.ctskill "
        "--registry .codetrials/skillchain/registry --confirm\n"
        "codetrials skillchain install billing-limits --repo . --dry-run\n"
        "```\n"
    )


def _email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: Safely reuse AI-agent skills across your repos\n\n"
        "Hi <name>,\n\n"
        "We built a local-first supply-chain layer for AI-agent skills and WorkGraph playbooks. "
        "It packages, scans, signs, and gates install/update/revoke behind policy and proofs — so "
        "teams reuse workflows without blindly copying untrusted skill files. Would a 15-minute "
        "walkthrough on a safe fixture be useful?\n\nThanks,\n<you>\n"
    )


def _feedback() -> str:
    return (
        "# Feedback form\n\n"
        "1. Did the conformance and scan checks match your review concerns?\n"
        "2. Were the inferred permissions and required approvals sensible?\n"
        "3. Was the compatibility check useful for your repo?\n"
        "4. Was the signing/provenance model clear?\n"
        "5. Would you publish and reuse packages from a private registry?\n"
    )


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "Package a verified playbook, scan it, sign it, publish it, and plan a safe install.\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full flow and the `/app/skillchain/*` dashboard, then issue an advisory and "
        "revoke a version to show the lifecycle.\n"
    )
