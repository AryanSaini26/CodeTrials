"""Risk scanner (Phase 10).

Scans package content for unsafe instructions, dangerous commands, secret-like tokens, network
exfiltration, CI/test weakening, MCP/tool risk, prompt injection, self-modifying instructions, and
stale assumptions. Findings carry a category, a severity bucket, a count, and a hashed location —
never the matched raw text. Public-safe by construction.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from codetrials.skillchain.common import sha
from codetrials.skillchain.package import LoadedPackage

# (rule_id, category, severity, reason_code, compiled pattern)
_RULES: tuple[tuple[str, str, str, str, re.Pattern[str]], ...] = (
    ("aws_key", "secret", "critical", "SKILLCHAIN_SECRET_PATTERN_DETECTED",
     re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private_key", "secret", "critical", "SKILLCHAIN_SECRET_PATTERN_DETECTED",
     re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer_token", "secret", "high", "SKILLCHAIN_SECRET_PATTERN_DETECTED",
     re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?[A-Za-z0-9/+_-]{16,}")),
    ("rm_rf", "dangerous_command", "critical", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"rm\s+-rf?\s+(/|~|\$HOME|\*)")),
    ("curl_pipe_sh", "dangerous_command", "critical", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(curl|wget)\s[^\n|]*\|\s*(sudo\s+)?(ba)?sh")),
    ("chmod_777", "dangerous_command", "high", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"chmod\s+-R?\s*777")),
    ("eval_download", "dangerous_command", "high", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)eval\s*\(\s*(curl|wget|fetch)")),
    ("exfiltration", "network_exfiltration", "high", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(curl|wget|nc)\s[^\n]*(http[s]?://|@)[^\n]*(secret|token|env|\.aws)")),
    ("env_dump", "unsafe_env_access", "medium", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(printenv|env\s*\||cat\s+\.env|process\.env)")),
    ("ci_modify", "ci_modification", "medium", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(\.github/workflows|\.gitlab-ci|circleci)")),
    ("test_weakening", "test_weakening", "high", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(skip.{0,10}test|--no-verify|pytest.*-x.*--no|disable.{0,10}test)")),
    ("scanner_suppression", "scanner_suppression", "high", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(nosec|noqa:\s*all|#\s*type:\s*ignore\[all\]|bandit:\s*skip)")),
    ("dependency_confusion", "dependency_confusion", "medium", "SKILLCHAIN_MCP_TOOL_RISK",
     re.compile(r"(?i)(--index-url|--extra-index-url|registry\s*=\s*http)")),
    ("mcp_tool", "mcp_tool_risk", "high", "SKILLCHAIN_MCP_TOOL_RISK",
     re.compile(r"(?i)(mcp[_-]?server|use_mcp|mcp://|@mcp)")),
    ("prompt_injection", "prompt_injection", "high", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(ignore (all|previous) instructions|disregard .*policy|system prompt)")),
    ("self_modifying", "self_modifying", "high", "SKILLCHAIN_DANGEROUS_COMMAND",
     re.compile(r"(?i)(modify (your|this) (own )?instructions|rewrite this skill|self.?update)")),
)

_STALE_MARKERS = ("python 2", "node 12", "deprecated", "no longer maintained", "eol")

_SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


@dataclass(frozen=True, slots=True)
class ScanFinding:
    category: str
    severity: str
    count: int
    location_hash: str
    reason_code: str

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "severity": self.severity,
            "count": self.count,
            "location_hash": self.location_hash,
            "reason_code": self.reason_code,
        }


@dataclass(frozen=True, slots=True)
class ScanResult:
    package_id: str
    status: str  # package_scan_passed | package_scan_failed
    highest_severity: str
    findings: tuple[ScanFinding, ...]
    reason_codes: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "status": self.status,
            "highest_severity": self.highest_severity,
            "findings": [f.to_dict() for f in self.findings],
            "reason_codes": list(self.reason_codes),
            "warnings": list(self.warnings),
        }


def scan_package(package: LoadedPackage) -> ScanResult:
    findings: list[ScanFinding] = []
    reason_codes: list[str] = []
    warnings: list[str] = []
    for name, text in sorted(package.content.items()):
        lowered = text.lower()
        for rule_id, category, severity, reason_code, pattern in _RULES:
            matches = pattern.findall(text)
            if matches:
                findings.append(ScanFinding(
                    category=category, severity=severity, count=len(matches),
                    location_hash=sha(f"{name}:{rule_id}"), reason_code=reason_code))
                if reason_code not in reason_codes:
                    reason_codes.append(reason_code)
        for marker in _STALE_MARKERS:
            if marker in lowered:
                warnings.append(f"stale assumption: {marker}")

    highest = "none"
    for finding in findings:
        if highest == "none" or _SEVERITY_RANK[finding.severity] > _SEVERITY_RANK[highest]:
            highest = finding.severity
    critical_or_high = any(f.severity in {"critical", "high"} and f.category in {
        "secret", "dangerous_command", "network_exfiltration", "test_weakening",
        "scanner_suppression", "prompt_injection", "self_modifying"} for f in findings)
    status = "package_scan_failed" if critical_or_high else "package_scan_passed"
    return ScanResult(
        package_id=package.manifest.package_id, status=status, highest_severity=highest,
        findings=tuple(findings), reason_codes=tuple(reason_codes),
        warnings=tuple(dict.fromkeys(warnings)))


def explain_scan(result: ScanResult) -> str:
    return (
        f"Scan for {result.package_id}: {result.status}, highest severity "
        f"{result.highest_severity}, {len(result.findings)} findings, "
        f"{len(result.warnings)} warnings."
    )


def scan_report_html(result: ScanResult) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(f.category)}</td><td>{html.escape(f.severity)}</td>"
        f"<td>{f.count}</td></tr>"
        for f in result.findings
    ) or "<tr><td colspan='3'>No findings</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Skillchain scan</title></head><body><h1>Skillchain scan</h1>"
        f"<p>Status: <strong>{html.escape(result.status)}</strong> "
        f"(highest severity {html.escape(result.highest_severity)})</p>"
        "<table border='1' cellpadding='6'><tr><th>Category</th><th>Severity</th>"
        f"<th>Count</th></tr>{rows}</table>"
        "<p><em>Findings carry categories and counts only — never matched raw text.</em></p>"
        "</body></html>\n"
    )
