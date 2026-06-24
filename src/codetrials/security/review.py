"""Security review package, questionnaire, and a redaction self-test.

Gives a security-conscious buyer a clear, non-overclaiming picture of what data
stays local, what can be uploaded, how redaction works, and the limits of the
sandbox.
"""

from __future__ import annotations

from dataclasses import dataclass

# Each section maps to docs/security/<name>.md and is assembled into the package.
SECTIONS: dict[str, str] = {
    "data-handling": (
        "## Data handling\n\n"
        "By default, everything runs locally. Evaluation runs, diffs, logs, traces, "
        "and artifacts stay on your machine or your self-hosted infrastructure. "
        "Nothing is uploaded unless you explicitly run `codetrials cloud upload`.\n"
    ),
    "threat-model": (
        "## Threat model\n\n"
        "CodeTrials evaluates *untrusted* agent output. The diff and any repo/Slack "
        "text are treated as data, never as instructions. The sandbox provides "
        "process/network isolation but is not a perfect security boundary; run "
        "untrusted code under `--sandbox hardened-docker`.\n"
    ),
    "redaction": (
        "## Redaction\n\n"
        "Secrets are scanned and redacted in diffs, logs, traces, prompts, and "
        "reports. Telemetry and cloud uploads enforce a field allowlist and refuse "
        "to send any payload containing a detected secret or a forbidden key "
        "(code, diff, prompt, logs, secrets, paths).\n"
    ),
    "cloud-upload-security": (
        "## Cloud upload security\n\n"
        "Cloud upload sends only a redacted report summary — scores, trust, finding "
        "counts, and hashes. Source, raw diffs, logs, hidden-test output, and "
        "secrets are never uploaded. Preview the exact payload with "
        "`codetrials cloud upload latest --dry-run`.\n"
    ),
    "self-hosted-security": (
        "## Self-hosted security\n\n"
        "Self-hosted deployments keep all data in your Postgres and object store. "
        "Nothing is exposed publicly by default; token auth gates private reports.\n"
    ),
    "runner-security": (
        "## Runner security\n\n"
        "Runners execute configured commands without an implicit shell, pass only an "
        "allowlisted environment, enforce timeouts with process-tree termination, "
        "and (in hardened mode) drop capabilities, disable the network, and use a "
        "read-only root filesystem.\n"
    ),
    "subprocess-sandboxing": (
        "## Subprocess sandboxing\n\n"
        "Commands run in detached Git worktrees. The hardened Docker sandbox adds "
        "cap-drop ALL, no-new-privileges, read-only rootfs, tmpfs, pid/mem/cpu "
        "limits, and `--network none`. Docker is not a perfect boundary; do not run "
        "fully untrusted code without additional isolation.\n"
    ),
    "supply-chain": (
        "## Supply chain\n\n"
        "CodeTrials is pure-Python with a small, pinned dependency set. Optional "
        "external scanners are invoked only if installed and skip gracefully "
        "otherwise. Releases are versioned and a schema version is surfaced by "
        "`codetrials self-test`.\n"
    ),
}


@dataclass(frozen=True, slots=True)
class RedactionTestResult:
    passed: bool
    checks: tuple[str, ...]
    problems: tuple[str, ...]


def security_package_markdown() -> str:
    """Assemble the full security review package."""
    parts = [
        "# CodeTrials security review package\n",
        "_Local-first by default. This package describes data handling, the threat "
        "model, redaction, and sandbox limits without overclaiming._\n",
        _data_flow(),
    ]
    parts.extend(SECTIONS[name] for name in SECTIONS)
    parts.append(
        "## Known limitations\n\n"
        "- The sandbox is isolation, not a guarantee against determined escapes.\n"
        "- Heuristic analyzers can miss or over-flag; they are advisory.\n"
        "- Redaction targets known secret patterns; review before sharing anything.\n"
    )
    parts.append(
        "## Responsible disclosure\n\n"
        "Report security issues privately via the contact in SECURITY.md.\n"
    )
    return "\n".join(parts)


def questionnaire_markdown() -> str:
    """A vendor-security questionnaire in Q&A form."""
    rows = [
        ("Does the tool upload source code?", "No. Local by default; uploads are opt-in."),
        ("What is uploaded if I opt in?", "A redacted summary only — no code/diffs/logs/secrets."),
        ("How are secrets handled?", "Scanned and redacted; uploads reject embedded secrets."),
        ("Where are artifacts stored?", "Locally, or in your self-hosted Postgres + object store."),
        ("Is there authentication?", "Token auth for private reports and the hosted backend."),
        ("How is untrusted code isolated?", "Detached worktrees; optional hardened sandbox."),
        ("Are external tools required?", "No. Built-in analyzers run without external deps."),
        ("Is the data multi-tenant/cloud?", "No multi-tenant SaaS; local-first and self-hosted."),
        ("How do I verify what happened?", "Tamper-evident evidence bundles and audit exports."),
    ]
    lines = ["# CodeTrials security questionnaire", "", "| Question | Answer |", "| --- | --- |"]
    lines.extend(f"| {q} | {a} |" for q, a in rows)
    return "\n".join(lines)


def run_redaction_test() -> RedactionTestResult:
    """Prove telemetry and cloud upload refuse to leak secrets/forbidden data."""
    from codetrials.cloud.redaction import CloudRedactionError, assert_upload_safe
    from codetrials.telemetry import TelemetryError, assert_no_forbidden

    checks: list[str] = []
    problems: list[str] = []

    secret = "AKIA1234567890ABCDEF"
    try:
        assert_upload_safe({"summary": {"note": f"token {secret}"}})
        problems.append("cloud upload did not reject an embedded secret")
    except CloudRedactionError:
        checks.append("cloud upload rejects embedded secrets")

    try:
        assert_upload_safe({"diff": "evil"})
        problems.append("cloud upload did not reject a forbidden key")
    except CloudRedactionError:
        checks.append("cloud upload rejects forbidden keys")

    try:
        assert_no_forbidden({"prompt": "secret prompt"})
        problems.append("telemetry did not reject a forbidden field")
    except TelemetryError:
        checks.append("telemetry rejects forbidden fields")

    return RedactionTestResult(
        passed=not problems, checks=tuple(checks), problems=tuple(problems)
    )


def _data_flow() -> str:
    return (
        "## Data flow\n\n"
        "```\n"
        "agent work (PR/diff/Slack)\n"
        "      | (local)\n"
        "  ingestion + redaction\n"
        "      | (local)\n"
        "  verification + policy + evidence\n"
        "      | (local)\n"
        "  report  --opt-in, redacted-->  hosted/self-hosted backend\n"
        "```\n"
    )
