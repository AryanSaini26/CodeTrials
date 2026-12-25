"""SOC 2 readiness mapping — honest, with no claim of certification."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Control:
    area: str
    status: str  # covered | partial | gap
    evidence: str


CONTROLS: tuple[Control, ...] = (
    Control(
        "access control", "partial",
        "Token auth and OIDC beta (`auth`), org membership and role mapping; no "
        "full RBAC/SSO suite yet.",
    ),
    Control(
        "audit logging", "covered",
        "Append-only audit log (`audit-log`) records sensitive actions with a "
        "forbidden-key guard; CSV/JSON export.",
    ),
    Control(
        "change management", "covered",
        "Approval workflow (`approvals`), policy-as-code, and policy packs gate "
        "risky changes.",
    ),
    Control(
        "data retention", "partial",
        "Configurable retention (`retention`) and deletion (`data delete-*`); "
        "org-level enforcement is local-first.",
    ),
    Control(
        "incident response", "partial",
        "Responsible disclosure in SECURITY.md and the evidence room; no on-call "
        "SLA during beta.",
    ),
    Control(
        "vendor management", "covered",
        "Procurement package, subprocessors doc, and self-hosted option remove "
        "third-party data sharing by default.",
    ),
    Control(
        "availability", "gap",
        "No hosted availability SLA yet; self-hosted availability is the "
        "customer's responsibility.",
    ),
    Control(
        "confidentiality", "covered",
        "Local-first; source/diffs/logs never leave by default; redaction proven "
        "by `security redaction-test`.",
    ),
    Control(
        "privacy", "covered",
        "Opt-in telemetry with a strict allowlist; redacted cloud uploads; "
        "anonymized-only data contributions.",
    ),
    Control(
        "security monitoring", "partial",
        "Security analyzers, attack packs, and alerting (`alerts`); no continuous "
        "hosted SOC.",
    ),
)


def readiness_summary() -> dict[str, int]:
    summary = {"covered": 0, "partial": 0, "gap": 0}
    for control in CONTROLS:
        summary[control.status] = summary.get(control.status, 0) + 1
    return summary


def render_readiness_markdown() -> str:
    summary = readiness_summary()
    lines = [
        "# CodeTrials SOC 2 readiness",
        "",
        "> CodeTrials is **not** SOC 2 certified. This maps existing features to "
        "common trust-service concerns to support pre-certification review and "
        "lists gaps honestly.",
        "",
        f"Covered: {summary['covered']} · Partial: {summary['partial']} · "
        f"Gaps: {summary['gap']}",
        "",
        "| Control area | Status | Evidence |",
        "| --- | --- | --- |",
    ]
    for control in CONTROLS:
        lines.append(f"| {control.area} | {control.status} | {control.evidence} |")
    gaps = [c for c in CONTROLS if c.status == "gap"]
    lines += ["", "## Honest gaps", ""]
    lines += [f"- {c.area}: {c.evidence}" for c in gaps] or ["- No outright gaps recorded."]
    lines += [""]
    return "\n".join(lines) + "\n"
