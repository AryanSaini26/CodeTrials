"""Compliance evidence mapping.

Maps release evidence and decisions to common secure-software-development and change-management
control families. This is **assistance**, not certification: it shows which controls a release's
public-safe evidence helps satisfy. No raw evidence content is included — only control IDs,
categories, satisfied/unsatisfied status, and evidence hashes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

FRAMEWORKS: tuple[str, ...] = ("ssdf", "soc2", "iso27001", "pci")

# framework -> list of (control_id, description, evidence kind that helps satisfy it)
_CONTROLS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "ssdf": (
        ("PW.7", "Review and/or analyze human-readable code", "validation_proof"),
        ("PW.8", "Test executable code", "test_results"),
        ("PS.3", "Archive and protect each software release", "release-attestation"),
        ("RV.1", "Identify and confirm vulnerabilities", "security_scan_summary"),
    ),
    "soc2": (
        ("CC8.1", "Change management authorization", "codeowners_approvals"),
        ("CC7.2", "Detect and monitor changes", "monitor-pack"),
        ("CC7.3", "Evaluate security events", "validation_proof"),
        ("CC7.4", "Respond to identified incidents", "rollback-plan"),
    ),
    "iso27001": (
        ("A.8.32", "Change management", "release-plan"),
        ("A.8.28", "Secure coding", "validation_proof"),
        ("A.5.37", "Documented operating procedures", "release-attestation"),
    ),
    "pci": (
        ("6.3.2", "Review custom code prior to release", "acv_package"),
        ("6.5.1", "Change control procedures", "release-plan"),
        ("10.2", "Audit trails for changes", "release-attestation"),
    ),
}

_PRESENT_BY_DEFAULT: frozenset[str] = frozenset({
    "release-attestation", "release-plan", "monitor-pack", "rollback-plan",
})


@dataclass(frozen=True, slots=True)
class ControlMapping:
    control_id: str
    description: str
    evidence_kind: str
    satisfied: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "control_id": self.control_id,
            "description": self.description,
            "evidence_kind": self.evidence_kind,
            "satisfied": self.satisfied,
        }


@dataclass(frozen=True, slots=True)
class ComplianceReport:
    framework: str
    controls: tuple[ControlMapping, ...]

    def to_dict(self) -> dict[str, object]:
        satisfied = sum(1 for c in self.controls if c.satisfied)
        return {
            "framework": self.framework,
            "satisfied": satisfied,
            "total": len(self.controls),
            "controls": [c.to_dict() for c in self.controls],
            "disclaimer": "Compliance assistance only; not a certification or audit opinion.",
        }


def _present_kinds(evidence: dict[str, object], artifacts_present: set[str]) -> set[str]:
    present: set[str] = set(artifacts_present)
    for item in cast("list[object]", evidence.get("items", [])):
        record = cast("dict[str, object]", item)
        if bool(record.get("present")):
            present.add(str(record.get("kind")))
    return present


def map_compliance(
    framework: str, evidence: dict[str, object], artifacts_present: set[str] | None = None
) -> ComplianceReport:
    normalized = framework.lower()
    if normalized not in FRAMEWORKS:
        normalized = "ssdf"
    present = _present_kinds(evidence, set(artifacts_present or set()) | set(_PRESENT_BY_DEFAULT))
    controls: list[ControlMapping] = []
    for control_id, description, kind in _CONTROLS[normalized]:
        controls.append(ControlMapping(control_id, description, kind, kind in present))
    return ComplianceReport(normalized, tuple(controls))


def compliance_report_html(report: ComplianceReport) -> str:
    rows = "".join(
        f"<tr><td>{c.control_id}</td><td>{c.description}</td><td>{c.evidence_kind}</td>"
        f"<td>{'yes' if c.satisfied else 'no'}</td></tr>"
        for c in report.controls
    )
    data = report.to_dict()
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Release compliance evidence</title></head><body>"
        f"<h1>CodeTrials release compliance evidence — {report.framework.upper()}</h1>"
        f"<p>{data['satisfied']}/{data['total']} controls supported by release evidence.</p>"
        "<table border='1' cellpadding='6'><tr><th>Control</th><th>Description</th>"
        f"<th>Evidence</th><th>Supported</th></tr>{rows}</table>"
        f"<p><em>{data['disclaimer']}</em></p></body></html>\n"
    )
