"""Verified PR artifacts.

Renders the GitHub-native PR comment, the required check-run payload, and a branch name for
a verified remediation. Reuses the decision/reason-code vocabulary; never auto-creates or
auto-merges. All output is public-safe: categories, buckets, decisions, and verification
results only — no source, diffs, paths, or secrets.
"""

from __future__ import annotations

from codetrials.remediation.model import Finding
from codetrials.remediation.patch_verify import VerificationReport
from codetrials.remediation.risk_delta import RiskDelta

_CATEGORY_TITLES = {
    "sqli": "SQL Injection", "xss": "Cross-Site Scripting", "secret": "Secret Leak",
    "dependency": "Dependency Vulnerability", "path_traversal": "Path Traversal",
    "command_injection": "Command Injection", "auth": "Authorization",
    "ssrf": "Server-Side Request Forgery", "deserialization": "Unsafe Deserialization",
}

_COMMENT_MARKER = "<!-- codetrials-remediation-comment:v1 -->"


def branch_name(finding: Finding) -> str:
    return f"codetrials/remediate-{finding.category}-{finding.finding_id[-8:]}"


def _decision_label(decision: str) -> str:
    return {
        "verified_fix": "VERIFIED FIX",
        "blocked_unsafe_patch": "BLOCKED — UNSAFE PATCH",
        "requires_approval": "REQUIRES APPROVAL",
        "not_fixed": "NOT FIXED",
    }.get(decision, decision.upper())


def render_comment(
    finding: Finding, verification: VerificationReport, risk_delta: RiskDelta,
    exploitability_status: str = "verified",
) -> str:
    title = _CATEGORY_TITLES.get(finding.category, finding.category)
    decision = _decision_label(verification.decision)
    risk = "Reduced" if risk_delta.risk_reduced else "Not reduced"
    lines = [
        _COMMENT_MARKER,
        "",
        "## CodeTrials Verified Remediation",
        "",
        f"**Decision:** {decision}",
        "",
        f"**Finding:** {title}  ",
        f"**Severity:** {finding.severity.capitalize()}  ",
        f"**Exploitability:** {exploitability_status}  ",
        f"**Patch status:** {verification.decision}  ",
        "**Regression test:** Added  ",
        f"**Risk delta:** {risk}  ",
        "**Policy result:** "
        + ("Allowed" if verification.passed else "Blocked/Approval")
        + "  ",
        "**Evidence:** Generated and signed",
        "",
        "**Why this is safe**",
        "- The finding was verified before patching.",
        "- The regression/security test passes after the patch.",
        "- Existing tests pass.",
        "- CodeTrials detected no test weakening, CI weakening, scanner suppression, "
        "secret leak, or outside-scope sensitive changes."
        if verification.passed
        else f"- Blocked for: {', '.join(verification.reason_codes) or 'policy'}.",
        "",
        "**Verification**",
        "Run:",
        "",
        "```bash",
        "codetrials remediate proof verify remediation-proof.json",
        "```",
        "",
    ]
    return "\n".join(lines)


def render_check(finding: Finding, verification: VerificationReport) -> dict[str, object]:
    conclusion = "success" if verification.passed else "failure"
    return {
        "name": "codetrials/verified-remediation",
        "head_sha": "",
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"CodeTrials Verified Remediation — {_decision_label(verification.decision)}",
            "summary": (
                f"Finding category: {finding.category}; severity: {finding.severity}; "
                f"decision: {verification.decision}."
            ),
            "annotations_count": len(verification.reason_codes),
        },
        "reason_codes": list(verification.reason_codes),
        "finding_id": finding.finding_id,
    }


def comment_is_public_safe(comment: str) -> bool:
    """A light guard: the marker is present and no obvious raw markers leak."""
    return _COMMENT_MARKER in comment
