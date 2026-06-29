"""Secret finding verifier.

Confirms whether a secret-like finding looks real using the shared kernel secret detector
over the *local* file (never the value). The public proof carries only the secret class and
a hash. Tests use the fake secret corpus only.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.exploitability import ExploitabilityProof, build_proof
from codetrials.remediation.model import Finding, content_hash


def _local_path(repo_root: Path, finding: Finding) -> Path | None:
    ref = finding.raw_private_ref
    if not ref:
        return None
    candidate = ref.split(":", 1)[0]
    path = repo_root / candidate
    return path if path.is_file() else None


def verify_secret_finding(
    finding: Finding, repo_root: Path | None = None
) -> ExploitabilityProof:
    from codetrials.kernel.secret_broker import detect_secrets
    from codetrials.kernel.simulate import classify_secret

    if repo_root is None:
        return build_proof(
            finding, status="likely_exploitable", method="secret_confirmation",
            risk_summary="secret-like value reported by scanner (no local context)",
            limitations=("no repo context; local confirmation skipped",),
        )
    path = _local_path(repo_root, finding)
    if path is None:
        return build_proof(
            finding, status="false_positive_candidate", method="secret_confirmation",
            risk_summary="reported secret file not found locally",
            limitations=("file not present; cannot confirm",),
        )
    content = path.read_text(encoding="utf-8", errors="replace")
    matches = detect_secrets(content)
    if not matches:
        return build_proof(
            finding, status="false_positive_candidate", method="secret_confirmation",
            risk_summary="no secret-like pattern confirmed in the local file",
            limitations=("pattern match did not confirm a secret",),
        )
    secret_class = classify_secret(content[matches[0].span[0]:matches[0].span[1]])
    return build_proof(
        finding, status="verified_exploitable", method="secret_confirmation",
        risk_summary=f"confirmed secret-like value (class: {secret_class})",
        fixture_hash=content_hash(secret_class),
        limitations=(),
    )


def secret_report_html(proof: ExploitabilityProof, secret_class: str = "unknown") -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Secret remediation</title></head><body>"
        "<h1>CodeTrials secret remediation report</h1>"
        f"<p>Finding: {proof.finding_id}</p>"
        f"<p>Status: <b>{proof.verification_status}</b></p>"
        f"<p>Secret class (no value shown): {secret_class}</p>"
        f"<p>{proof.risk_summary}</p>"
        "<p><em>Secret values are never included; only class and hash.</em></p>"
        "</body></html>\n"
    )
