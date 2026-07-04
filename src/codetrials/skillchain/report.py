"""Skillchain report.

Renders a polished report (HTML or Markdown) for engineering, platform, AppSec, and executive
reviewers: package summary, conformance, permissions, scan, compatibility, sandbox, signature/
provenance, install decision, limitations, and proof verification. Buckets, categories, statuses,
and hashes only — no source, prompts, or individual metrics.
"""

from __future__ import annotations

import html

from codetrials.skillchain.pipeline import SkillchainArtifacts
from codetrials.skillchain.proof import SkillchainProof, verify_skillchain_proof

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "package_summary",
    "conformance",
    "permissions",
    "skill_bom",
    "scan_result",
    "tool_analysis",
    "compatibility",
    "sandbox_validation",
    "signature_provenance",
    "install_decision",
    "limitations",
    "proof_verification",
)

_LIMITATIONS = (
    "A package is never declared safe globally; trust is scoped to this repo and policy.",
    "Text instructions are not treated as harmless; the scanner inspects content for risk.",
    "Install, publish, update, and revoke are confirm-gated; nothing is auto-installed/auto-run.",
    "Every value is a category, bucket, status, or hash — no source, diffs, prompts, or secrets.",
    "Demo data is synthetic and local; no production, customer, or revenue data is used.",
)


def _proof_status(proof: SkillchainProof | None) -> str:
    if proof is None:
        return "no proof generated"
    return "VALID" if verify_skillchain_proof(proof) else "INVALID"


def _executive_summary(artifacts: SkillchainArtifacts, proof: SkillchainProof | None) -> str:
    manifest = artifacts.manifest
    return (
        f"Skillchain package '{manifest.get('name')}@{manifest.get('version')}' "
        f"({manifest.get('package_type')}). Conformance: {artifacts.conformance.get('status')}; "
        f"scan: {artifacts.scan.get('status')}; compatibility: "
        f"{artifacts.compatibility.get('compatibility_bucket')}; install decision: "
        f"{artifacts.install_plan.get('decision')}. Proof: {_proof_status(proof)}."
    )


def build_report_markdown(
    artifacts: SkillchainArtifacts, proof: SkillchainProof | None = None
) -> str:
    manifest = artifacts.manifest
    lines = [
        "# CodeTrials Skillchain report", "", "## Executive summary", "",
        _executive_summary(artifacts, proof), "",
        "## Package summary", "",
        f"- Name: {manifest.get('name')}",
        f"- Version: {manifest.get('version')}",
        f"- Type: {manifest.get('package_type')}",
        f"- Source kind: {manifest.get('source_kind')}",
        "", "## Trust checks", "",
        f"- Conformance: {artifacts.conformance.get('status')}",
        f"- Scan: {artifacts.scan.get('status')} "
        f"(highest severity {artifacts.scan.get('highest_severity')})",
        f"- Permissions highest risk: {artifacts.permissions.get('highest_risk_bucket')}",
        f"- Compatibility: {artifacts.compatibility.get('compatibility_bucket')}",
        f"- Sandbox: {artifacts.sandbox_validation.get('status')}",
        f"- Signature: {artifacts.signature.get('status')}",
        f"- Install decision: {artifacts.install_plan.get('decision')}",
        "", "## Limitations", "",
    ]
    lines += [f"- {item}" for item in _LIMITATIONS]
    lines += ["", "## Proof verification", "", f"- Status: {_proof_status(proof)}",
              f"- Proof id: {proof.proof_id if proof else 'n/a'}", "",
              "Public-safe report generated from local, aggregate artifacts. No production data."]
    return "\n".join(lines) + "\n"


def build_report_html(
    artifacts: SkillchainArtifacts, proof: SkillchainProof | None = None
) -> str:
    def esc(value: object) -> str:
        return html.escape(str(value))

    limits = "".join(f"<li>{esc(item)}</li>" for item in _LIMITATIONS)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Skillchain report</title></head><body>"
        "<h1>CodeTrials Skillchain report</h1>"
        f"<h2>Executive summary</h2><p>{esc(_executive_summary(artifacts, proof))}</p>"
        "<h2>Trust checks</h2><table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Result</th></tr>"
        f"<tr><td>Conformance</td><td>{esc(artifacts.conformance.get('status'))}</td></tr>"
        f"<tr><td>Scan</td><td>{esc(artifacts.scan.get('status'))}</td></tr>"
        "<tr><td>Permissions</td><td>"
        f"{esc(artifacts.permissions.get('highest_risk_bucket'))}</td></tr>"
        "<tr><td>Compatibility</td><td>"
        f"{esc(artifacts.compatibility.get('compatibility_bucket'))}</td></tr>"
        f"<tr><td>Sandbox</td><td>{esc(artifacts.sandbox_validation.get('status'))}</td></tr>"
        f"<tr><td>Signature</td><td>{esc(artifacts.signature.get('status'))}</td></tr>"
        f"<tr><td>Install</td><td>{esc(artifacts.install_plan.get('decision'))}</td></tr>"
        "</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        f"<h2>Proof verification</h2><p>Status: <strong>{esc(_proof_status(proof))}</strong></p>"
        "<p><em>Public-safe report from local artifacts. No package is declared globally safe.</em>"
        "</p></body></html>\n"
    )
