"""Integration health and doctor (Phase 17).

Source-free integration readiness/health for the Evidence Router. Reports which checks pass and
separates blocking from advisory issues. Never prints secret values; reports env-name presence only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.config import parse_config, validate_config
from codetrials.evidence_router.evidence import validate_evidence
from codetrials.evidence_router.export_proof import verify_export_proof
from codetrials.evidence_router.exports import mock_transport_for, secret_env_status
from codetrials.evidence_router.finding import validate_finding
from codetrials.evidence_router.previews import validate_preview
from codetrials.evidence_router.profiles import validate_profile

SCHEMA_VERSION = "1.0"


@dataclass(frozen=True, slots=True)
class HealthCheck:
    name: str
    status: str  # "pass" | "warn" | "fail"
    severity: str  # "blocking" | "advisory"
    detail: str

    def to_public_dict(self) -> dict[str, object]:
        return {"name": self.name, "status": self.status, "severity": self.severity,
                "detail": self.detail}


def _check(name: str, ok: bool, severity: str, detail_ok: str, detail_bad: str) -> HealthCheck:
    return HealthCheck(name, "pass" if ok else ("warn" if severity == "advisory" else "fail"),
                       severity, detail_ok if ok else detail_bad)


def build_health(
    *,
    config_text: str | None = None,
    profile: str = "slack-security",
    finding: object = None,
    evidence: object = None,
    preview: object = None,
    export_proof: object = None,
    env: dict[str, str] | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free integration health report for a destination profile."""
    config_ok, _ = validate_config(config_text) if config_text else (True, [])
    settings = parse_config(config_text)
    profile_ok = bool(validate_profile(profile)["valid"])
    finding_ok = bool(validate_finding(finding)["valid"]) if finding is not None else False
    evidence_ok = bool(validate_evidence(evidence)["valid"]) if evidence is not None else False
    preview_ok = bool(validate_preview(preview)["valid"]) if preview is not None else False
    proof_ok = verify_export_proof(export_proof) if export_proof is not None else False
    env_status = secret_env_status(profile, env)
    env_ok = bool(env_status) and all(env_status.values()) if env_status else False
    live_disabled = not bool(settings.get("allow_live_exports", False))
    mock_ok = mock_transport_for("webhook").deliver("webhook", profile, "h")["delivered"] is True

    checks = [
        _check("config valid", config_ok, "blocking",
               "config is source-free and preview-first", "config invalid"),
        _check("profile valid", profile_ok, "blocking",
               "destination profile valid", "destination profile invalid"),
        _check("finding valid", finding_ok, "blocking",
               "finding is source-free and valid", "no valid finding present"),
        _check("evidence linked", evidence_ok, "advisory",
               "routing evidence linked", "routing evidence missing"),
        _check("preview generated", preview_ok, "advisory",
               "destination preview generated", "no destination preview"),
        _check("export proof valid", proof_ok, "advisory",
               "export proof verifies", "export proof missing or invalid"),
        _check("secret env names configured", env_ok, "advisory",
               "required secret env names present", "secret env names not configured"),
        _check("live export disabled by default", live_disabled, "blocking",
               "live exports disabled (dry-run/confirm-gated)", "live exports must be disabled"),
        _check("mock transport healthy", mock_ok, "advisory",
               "mocked transport records delivery without network I/O", "mock transport unhealthy"),
    ]
    blocking_failures = [c for c in checks if c.severity == "blocking" and c.status == "fail"]
    advisory_issues = [c for c in checks if c.severity == "advisory" and c.status != "pass"]
    state = "route_ready" if not blocking_failures else "route_insufficient_evidence"

    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "destination_profile": profile,
        "state": state,
        "blocking_failure_count": len(blocking_failures),
        "advisory_issue_count": len(advisory_issues),
        "secret_env_names_present": env_status,
        "checks": [c.to_public_dict() for c in checks],
        "reason_codes": (
            ["ROUTER_REPORT_READY"] if not blocking_failures else ["ROUTER_CONFIG_INVALID"]),
        "limitations": [
            "health_reports_check_status_and_env_name_presence_only",
            "never_prints_secret_values_or_destination_identifiers",
        ],
    }
    if find_forbidden_keys(report):
        report["reason_codes"] = ["ROUTER_PRIVACY_VIOLATION"]
    return report


def explain_health(report: object) -> str:
    if not isinstance(report, dict):
        return "Integration health: unknown."
    data = cast("dict[str, object]", report)
    return (
        f"Integration health [{data.get('destination_profile', 'unknown')}]: "
        f"{data.get('state', 'unknown')} "
        f"({data.get('blocking_failure_count', 0)} blocking, "
        f"{data.get('advisory_issue_count', 0)} advisory). "
        "Source-free: check statuses and env-name presence only; no secret values."
    )
