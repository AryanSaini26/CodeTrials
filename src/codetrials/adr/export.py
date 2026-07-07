"""ADR SOC/SIEM export (Phase 25).

Renders ADR alerts in common security formats: generic JSON, Splunk-HEC-shaped, Elastic-shaped,
Sigma-style rule, and markdown. Exports carry only categories, buckets, hashes, reason codes, and
signatures — never raw logs, payloads, prompts, paths, names, emails, or secret values.
"""

from __future__ import annotations

import json
from typing import cast

import yaml

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"
EXPORT_FORMATS: tuple[str, ...] = (
    "generic-json", "splunk-hec", "elastic", "sigma", "markdown",
)

_LEVEL = {"critical": "critical", "high": "high", "medium": "medium", "low": "low",
          "unknown": "informational"}


def build_alert(
    incidents: dict[str, object] | None,
    score: dict[str, object] | None = None,
    response_result: dict[str, object] | None = None,
) -> dict[str, object]:
    """Build a public-safe ADR alert from incidents, score, and response result."""
    incident_list = cast(
        "list[dict[str, object]]", (incidents or {}).get("incidents", []) or [])
    alert_incidents = [
        {
            "friendly_id": inc.get("friendly_id"),
            "incident_category": inc.get("incident_category"),
            "severity": inc.get("severity"),
            "confidence": inc.get("confidence"),
            "reason_codes": inc.get("reason_codes", []),
            "evidence_hashes": inc.get("evidence_hashes", []),
        }
        for inc in incident_list
    ]
    overall = str((score or {}).get("overall_risk_bucket", "unknown"))
    alert: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_alert",
        "source": "codetrials-adr",
        "mode": "local_demo",
        "overall_risk_bucket": overall,
        "incident_count": len(alert_incidents),
        "incidents": alert_incidents,
        "response_state": (response_result or {}).get("state", "none"),
    }
    alert["alert_id"] = make_id("ctadralert", {"incidents": alert_incidents, "risk": overall})
    alert["alert_hash"] = hash_obj(alert_incidents)
    if find_forbidden_keys(alert):  # pragma: no cover - defensive
        alert["incidents"] = []
        alert["redaction_applied"] = True
    return alert


def render_alert(alert: dict[str, object], fmt: str) -> str:
    if fmt == "generic-json":
        return json.dumps(alert, indent=2, sort_keys=True) + "\n"
    if fmt == "splunk-hec":
        event = {
            "sourcetype": "codetrials:adr:alert",
            "source": alert.get("source"),
            "event": alert,
        }
        return json.dumps(event, indent=2, sort_keys=True) + "\n"
    if fmt == "elastic":
        doc = {
            "event": {
                "kind": "alert",
                "module": "codetrials_adr",
                "category": "intrusion_detection",
                "risk_score_norm": alert.get("overall_risk_bucket"),
            },
            "codetrials": {"adr": alert},
        }
        return json.dumps(doc, indent=2, sort_keys=True) + "\n"
    if fmt == "sigma":
        return _render_sigma(alert)
    if fmt == "markdown":
        return _render_markdown(alert)
    raise ValueError(f"unknown export format: {fmt}")


def _render_sigma(alert: dict[str, object]) -> str:
    incidents = cast("list[dict[str, object]]", alert.get("incidents", []) or [])
    categories = sorted({str(inc.get("incident_category")) for inc in incidents}) or ["unknown"]
    overall = str(alert.get("overall_risk_bucket", "unknown"))
    rule = {
        "title": "CodeTrials ADR risky agent session",
        "id": alert.get("alert_id"),
        "status": "experimental",
        "description": (
            "Detects risky AI coding-agent behavior correlated by CodeTrials Agent Detection "
            "& Response."),
        "logsource": {"product": "codetrials", "service": "adr"},
        "detection": {
            "selection": {"incident_category": categories},
            "condition": "selection",
        },
        "level": _LEVEL.get(overall, "medium"),
        "tags": [f"codetrials.adr.{cat}" for cat in categories],
    }
    return "# CodeTrials ADR Sigma rule (public-safe).\n" + yaml.safe_dump(rule, sort_keys=False)


def _render_markdown(alert: dict[str, object]) -> str:
    incidents = cast("list[dict[str, object]]", alert.get("incidents", []) or [])
    lines = [
        "# CodeTrials ADR alert",
        "",
        f"Mode: {alert.get('mode')} · overall risk: {alert.get('overall_risk_bucket')}",
        f"Incidents: {alert.get('incident_count')}",
        "",
        "| Incident | Category | Severity | Confidence |",
        "| --- | --- | --- | --- |",
    ]
    for inc in incidents:
        lines.append(
            f"| {inc.get('friendly_id')} | {inc.get('incident_category')} | "
            f"{inc.get('severity')} | {inc.get('confidence')} |")
    lines.extend(("", "_Public-safe alert: categories, buckets, reason codes, and hashes only._"))
    return "\n".join(lines) + "\n"


def default_extension(fmt: str) -> str:
    return {
        "generic-json": "json", "splunk-hec": "json", "elastic": "json",
        "sigma": "sigma.yaml", "markdown": "md",
    }.get(fmt, "txt")
