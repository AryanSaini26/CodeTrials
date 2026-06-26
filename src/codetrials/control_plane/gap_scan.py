"""Enterprise deployment hardening gap scan — what blocks enterprise pilots?"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class GapCheck:
    area: str
    status: str  # pass | warn | fail
    detail: str
    remediation: str


def _doc_exists(repo_root: Path, *names: str) -> bool:
    return any((repo_root / name).is_file() for name in names)


def run_gap_scan(repo_root: Path) -> list[GapCheck]:
    checks: list[GapCheck] = []

    auth_configured = (repo_root / ".codetrials" / "auth.yaml").is_file()
    checks.append(
        GapCheck(
            "auth mode", "pass" if auth_configured else "warn",
            "auth.yaml present" if auth_configured else "local token only",
            "Run `codetrials auth configure oidc`.",
        )
    )
    checks.append(
        GapCheck("RBAC", "warn", "org roles exist (owner/admin/dev/viewer); no full RBAC UI",
                 "Use org membership roles; full RBAC is post-pilot."))
    checks.append(
        GapCheck("audit log", "pass", "append-only audit log available",
                 "Export with `codetrials audit-log export`."))
    retention = (repo_root / ".codetrials" / "retention.json").is_file()
    checks.append(
        GapCheck("data retention", "pass" if retention else "warn",
                 "retention policy set" if retention else "no retention policy",
                 "Run `codetrials retention set --reports-days 90`."))
    checks.append(
        GapCheck("data deletion", "pass", "data delete-report/delete-org available",
                 "Use `codetrials data delete-*`."))
    checks.append(
        GapCheck("self-hosted deploy", "pass", "self-hosted compose available",
                 "See `codetrials deploy`."))
    checks.append(
        GapCheck("SSO/OIDC", "pass" if auth_configured else "warn",
                 "OIDC beta available", "Configure OIDC for SSO."))
    checks.append(
        GapCheck("TLS config", "warn", "terminate TLS at your proxy/ingress",
                 "Document TLS termination for the hosted/self-hosted backend."))
    backup_docs = _doc_exists(repo_root, "docs/control-plane-backup.md", "docs/backup.md")
    checks.append(
        GapCheck("backup/restore", "pass", "backup/restore commands available",
                 "Run `codetrials backup create`." if backup_docs else "Document backups."))
    checks.append(
        GapCheck("artifact storage", "warn", "local/object store depending on deployment",
                 "Configure object storage for self-hosted at scale."))
    checks.append(
        GapCheck("SIEM export", "pass", "SARIF/Splunk/Datadog exports available",
                 "Use `codetrials export --format ...`."))
    has_support = _doc_exists(repo_root, "docs/procurement/support-policy.md")
    checks.append(
        GapCheck("support docs", "pass" if has_support else "warn",
                 "support policy doc", "Add a support policy doc."))
    checks.append(
        GapCheck("incident response", "warn", "responsible disclosure in SECURITY.md",
                 "Add an incident-response runbook."))
    checks.append(
        GapCheck("vulnerability disclosure", "pass" if _doc_exists(repo_root, "SECURITY.md")
                 else "fail", "SECURITY.md present" if _doc_exists(repo_root, "SECURITY.md")
                 else "no SECURITY.md", "Add SECURITY.md with a disclosure process."))
    return checks


def gap_scan_summary(checks: list[GapCheck]) -> dict[str, int]:
    summary = {"pass": 0, "warn": 0, "fail": 0}
    for check in checks:
        summary[check.status] = summary.get(check.status, 0) + 1
    return summary


def gap_scan_markdown(checks: list[GapCheck]) -> str:
    summary = gap_scan_summary(checks)
    lines = [
        "# Enterprise gap scan",
        "",
        f"Pass: {summary['pass']} · Warn: {summary['warn']} · Fail: {summary['fail']}",
        "",
        "| Area | Status | Detail | Remediation |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        lines.append(f"| {check.area} | {check.status} | {check.detail} | {check.remediation} |")
    lines.append("")
    return "\n".join(lines) + "\n"
