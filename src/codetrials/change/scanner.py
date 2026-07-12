"""External scanner evidence bridge (Phase 4).

Ingests external scanner *status* as source-free evidence. CodeTrials does not run scanners and
never stores raw findings, code snippets, file paths, URLs, repo names, or issue descriptions — only
a scanner category, status/severity/count/freshness/scope/blocking buckets, and an artifact hash.
Complements Snyk/SonarQube/Semgrep/GitHub Code Scanning/CodeQL/Dependabot; it does not replace them.
"""

from __future__ import annotations

from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.change.reasons import (
    SCANNER_CATEGORIES,
    SCANNER_STATUS_BUCKETS,
    SEVERITY_BUCKETS,
    worst_risk_bucket,
)

SCHEMA_VERSION = "1.0"

_SEVERITY_ALIASES: dict[str, str] = {
    "none": "unknown", "info": "low", "note": "low", "warning": "medium", "error": "high",
    "moderate": "medium",
}
_SCOPE_BUCKETS: tuple[str, ...] = ("full", "incremental", "partial", "unknown")
_BLOCKING_BUCKETS: tuple[str, ...] = ("blocking", "advisory", "none", "unknown")


def _status_bucket(value: object) -> str:
    text = str(value).lower()
    mapping = {"pass": "passed", "success": "passed", "fail": "failed", "failure": "failed",
               "warn": "warning"}
    text = mapping.get(text, text)
    return text if text in SCANNER_STATUS_BUCKETS else "unknown"


def _issue_count_bucket(value: object) -> str:
    if isinstance(value, int):
        if value <= 0:
            return "none"
        if value <= 3:
            return "few"
        if value <= 10:
            return "several"
        return "many"
    text = str(value)
    return text if text in ("none", "few", "several", "many") else "unknown"


def _severity_bucket(value: object) -> str:
    text = str(value).lower()
    text = _SEVERITY_ALIASES.get(text, text)
    return text if text in SEVERITY_BUCKETS else "unknown"


def _freshness_bucket(value: object) -> str:
    text = str(value).lower()
    return text if text in ("fresh", "current", "stale", "unknown") else "unknown"


def _enum(value: object, allowed: tuple[str, ...]) -> str:
    text = str(value).lower()
    return text if text in allowed else "unknown"


def _scanner_entry(raw: object) -> dict[str, object]:
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    category = str(data.get("scanner", data.get("scanner_category", "unknown"))).lower()
    if category not in SCANNER_CATEGORIES:
        category = "other" if category else "unknown"
    entry: dict[str, object] = {
        "scanner_category": category,
        "scanner_status_bucket": _status_bucket(data.get("status", "unknown")),
        "issue_count_bucket": _issue_count_bucket(data.get("issue_count", data.get("issues"))),
        "highest_severity_bucket": _severity_bucket(data.get("highest_severity", "unknown")),
        "scan_freshness_bucket": _freshness_bucket(data.get("freshness", "unknown")),
        "scan_scope_bucket": _enum(data.get("scope", "unknown"), _SCOPE_BUCKETS),
        "blocking_status_bucket": _enum(data.get("blocking", "unknown"), _BLOCKING_BUCKETS),
        "reason_codes": ["CHANGE_SCANNER_EVIDENCE_READY"],
    }
    entry["artifact_hash"] = hash_obj(entry)
    return entry


def ingest_fixture(raw: object) -> dict[str, object]:
    """Ingest scanner-status fixtures into source-free scanner evidence."""
    scanners_raw: list[object]
    if isinstance(raw, dict) and "scanners" in raw:
        value = cast("dict[str, object]", raw).get("scanners")
        scanners_raw = list(cast("list[object]", value)) if isinstance(value, list) else []
    elif isinstance(raw, list):
        scanners_raw = list(cast("list[object]", raw))
    else:
        scanners_raw = [raw] if raw else []

    entries = [_scanner_entry(item) for item in scanners_raw]
    statuses = [str(e["scanner_status_bucket"]) for e in entries]
    severities = tuple(str(e["highest_severity_bucket"]) for e in entries)
    overall = (
        "failed" if "failed" in statuses else
        "warning" if "warning" in statuses else
        "passed" if statuses and all(s == "passed" for s in statuses) else
        "missing" if not statuses else "unknown")
    missing = not entries
    return {
        "schema_version": SCHEMA_VERSION,
        "scanner_count": len(entries),
        "scanners": entries,
        "overall_status_bucket": overall,
        "highest_severity_bucket": worst_risk_bucket(severities),
        "missing": missing,
        "state": "change_scanner_evidence_missing" if missing else "change_requires_review",
        "reason_code": (
            "CHANGE_SCANNER_EVIDENCE_MISSING" if missing else "CHANGE_SCANNER_EVIDENCE_READY"),
    }


def validate_evidence(evidence: object) -> dict[str, object]:
    if not isinstance(evidence, dict):
        return {"valid": False, "forbidden": [], "state": "change_evidence_invalid"}
    data = cast("dict[str, object]", evidence)
    forbidden = find_forbidden_keys(data)
    scanners = data.get("scanners")
    structural = isinstance(scanners, list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "scanner_count": len(cast("list[object]", scanners)) if structural else 0,
        "state": "change_requires_review" if ok else "change_evidence_invalid",
        "reason_code": (
            "CHANGE_SCANNER_EVIDENCE_READY" if ok else (
                "CHANGE_PRIVACY_VIOLATION" if forbidden else "CHANGE_RECORD_INVALID")),
    }


def explain_evidence(evidence: object) -> str:
    if not isinstance(evidence, dict):
        return "Scanner evidence: unknown."
    data = cast("dict[str, object]", evidence)
    if data.get("missing"):
        return (
            "Scanner evidence: none available — recorded honestly as "
            "change_scanner_evidence_missing. CodeTrials ingests scanner status; it does not run "
            "scanners.")
    entries = cast("list[dict[str, object]]", data.get("scanners", []))
    names = ", ".join(str(e.get("scanner_category")) for e in entries)
    return (
        f"Scanner evidence: {data.get('scanner_count', 0)} scanner(s) [{names}], overall "
        f"{data.get('overall_status_bucket', 'unknown')}, highest severity "
        f"{data.get('highest_severity_bucket', 'unknown')}. "
        "Status buckets and hashes only — no raw findings, code, paths, or URLs."
    )
