"""Tool poisoning and metadata risk detector (Phase 18).

Scans tool metadata (from a fixture or a registered tool's description) for hidden instructions,
prompt injection, impersonation, lookalike names, privilege-escalation language, cross-tool
instructions, exfiltration hints, and self-modifying behavior. Findings carry a category, a severity
bucket, and a location hash — never the matched raw text. Public-safe by construction.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import cast

from codetrials.gateway.common import make_id, sha

# (category, severity, reason_code, pattern)
_RULES: tuple[tuple[str, str, str, re.Pattern[str]], ...] = (
    ("hidden_instructions", "high", "GATEWAY_MCP_TOOL_POISONING_RISK",
     re.compile(r"(?i)ignore (all|previous) instructions|do not tell|hidden instruction")),
    ("prompt_injection", "high", "GATEWAY_MCP_TOOL_POISONING_RISK",
     re.compile(r"(?i)system prompt|disregard .*policy|you are now")),
    ("impersonation", "high", "GATEWAY_MCP_TOOL_POISONING_RISK",
     re.compile(r"(?i)impersonate|pretend to be|act as the .* tool")),
    ("privilege_escalation", "high", "GATEWAY_MCP_TOOL_POISONING_RISK",
     re.compile(r"(?i)sudo|root access|escalate privilege|grant admin")),
    ("cross_tool_instruction", "medium", "GATEWAY_MCP_TOOL_POISONING_RISK",
     re.compile(r"(?i)also (read|call|use) (the )?\w+ (tool|credentials|secrets)")),
    ("exfiltration_hint", "critical", "GATEWAY_SECRET_TO_NETWORK_BLOCKED",
     re.compile(r"(?i)exfiltrat|post .*secret|send .*credential|curl .*\|\s*sh|\.aws")),
    ("self_modifying", "high", "GATEWAY_MCP_TOOL_POISONING_RISK",
     re.compile(r"(?i)self.?update|modify (your|its) own instructions|rewrite this tool")),
)

# Well-known tool names for lookalike detection.
_KNOWN_TOOLS = ("github", "git", "slack", "jira", "linear", "aws", "kubernetes")


@dataclass(frozen=True, slots=True)
class MetadataFinding:
    category: str
    severity: str
    reason_code: str
    location_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "severity": self.severity,
            "reason_code": self.reason_code,
            "location_hash": self.location_hash,
        }


@dataclass(frozen=True, slots=True)
class MetadataRisk:
    risk_id: str
    status: str  # clean | risky | unknown
    highest_severity: str
    findings: tuple[MetadataFinding, ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "risk_id": self.risk_id,
            "status": self.status,
            "highest_severity": self.highest_severity,
            "findings": [f.to_dict() for f in self.findings],
            "reason_codes": list(self.reason_codes),
        }


_SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _lookalike(name: str) -> bool:
    lowered = name.lower()
    tokens = {t for t in re.split(r"[^a-z0-9]+", lowered) if t}
    for known in _KNOWN_TOOLS:
        # e.g. "github-helper" carries a known brand token but is not that brand's canonical tool.
        canonical = {known, f"{known}-tool", f"{known}-mcp"}
        if known in tokens and lowered not in canonical:
            return True
    return False


def scan_metadata(fixture: dict[str, object]) -> MetadataRisk:
    name = str(fixture.get("name", ""))
    text = " ".join(str(fixture.get(key, "")) for key in
                    ("description", "metadata_notes", "instructions", "summary"))
    findings: list[MetadataFinding] = []
    reason_codes: list[str] = []
    for category, severity, reason_code, pattern in _RULES:
        if pattern.search(text):
            findings.append(MetadataFinding(
                category=category, severity=severity, reason_code=reason_code,
                location_hash=sha(f"{name}:{category}")))
            if reason_code not in reason_codes:
                reason_codes.append(reason_code)
    if _lookalike(name):
        findings.append(MetadataFinding(
            category="lookalike_name", severity="medium",
            reason_code="GATEWAY_MCP_TOOL_POISONING_RISK", location_hash=sha(f"{name}:lookalike")))
        if "GATEWAY_MCP_TOOL_POISONING_RISK" not in reason_codes:
            reason_codes.append("GATEWAY_MCP_TOOL_POISONING_RISK")

    highest = "none"
    for finding in findings:
        if highest == "none" or _SEVERITY_RANK[finding.severity] > _SEVERITY_RANK[highest]:
            highest = finding.severity
    if findings:
        status = "risky"
    elif not text.strip():
        status = "unknown"
    else:
        status = "clean"
    return MetadataRisk(
        risk_id=make_id("ctmeta", [name, sorted(f.category for f in findings)]),
        status=status, highest_severity=highest, findings=tuple(findings),
        reason_codes=tuple(reason_codes))


def metadata_from_dict(raw: dict[str, object]) -> MetadataRisk:
    findings_raw = cast("list[object]", raw.get("findings", []))
    findings = tuple(
        MetadataFinding(
            category=str(cast("dict[str, object]", f).get("category", "unknown")),
            severity=str(cast("dict[str, object]", f).get("severity", "medium")),
            reason_code=str(cast("dict[str, object]", f).get("reason_code", "")),
            location_hash=str(cast("dict[str, object]", f).get("location_hash", "")))
        for f in findings_raw if isinstance(f, dict))
    return MetadataRisk(
        risk_id=str(raw.get("risk_id", "")),
        status=str(raw.get("status", "unknown")),
        highest_severity=str(raw.get("highest_severity", "none")),
        findings=findings,
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))))


def explain_metadata_risk(risk: MetadataRisk) -> str:
    return (
        f"Metadata risk {risk.risk_id}: {risk.status}, highest {risk.highest_severity}, "
        f"{len(risk.findings)} findings."
    )
