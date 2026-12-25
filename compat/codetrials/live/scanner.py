"""Live scanner status bridge for v3.4 assurance runs."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.change.scanner import explain_evidence, ingest_fixture, validate_evidence
from codetrials.risk import scan_and_redact

RAW_SCANNER_KEYS: frozenset[str] = frozenset({
    "artifactLocation",
    "body",
    "codeFlows",
    "diff",
    "locations",
    "message",
    "physicalLocation",
    "raw_findings",
    "results",
    "runs",
    "sarif",
    "snippet",
    "text",
})


def load_scanner_artifact(path: Path) -> dict[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"{path}: scanner artifact must be a JSON object")
    return cast("dict[str, object]", value)


def ingest_scanner_artifact(raw: Mapping[str, object]) -> dict[str, object]:
    private = _raw_scanner_keys(raw)
    if private:
        raise ValueError(f"raw scanner details rejected: {', '.join(sorted(private))}")
    evidence = ingest_fixture(raw)
    _assert_source_free(evidence, source="scanner-evidence.json")
    validation = validate_evidence(evidence)
    if not validation["valid"]:
        raise ValueError(f"scanner evidence invalid: {validation}")
    return evidence


def missing_scanner_evidence() -> dict[str, object]:
    evidence = ingest_fixture({})
    _assert_source_free(evidence, source="scanner-evidence.json")
    return evidence


def summarize_scanner_status(evidence: dict[str, object] | None) -> dict[str, object]:
    active = evidence or missing_scanner_evidence()
    summary: dict[str, object] = {
        "schema_version": "3.4",
        "state": "live_scanner_status_ready",
        "scanner_count": active.get("scanner_count", 0),
        "overall_status_bucket": active.get("overall_status_bucket", "missing"),
        "highest_severity_bucket": active.get("highest_severity_bucket", "unknown"),
        "missing": bool(active.get("missing", True)),
        "artifact_hash": hash_obj(active),
        "explanation": explain_evidence(active),
        "reason_codes": [active.get("reason_code", "CHANGE_SCANNER_EVIDENCE_MISSING")],
    }
    _assert_source_free(summary, source="live-scanner-status.json")
    return summary


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _raw_scanner_keys(value: object, *, prefix: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, nested in cast("dict[object, object]", value).items():
            text = str(key)
            dotted = f"{prefix}.{text}" if prefix else text
            if text in RAW_SCANNER_KEYS or text.lower() in RAW_SCANNER_KEYS:
                found.append(dotted)
            found.extend(_raw_scanner_keys(nested, prefix=dotted))
    elif isinstance(value, list):
        for index, nested in enumerate(cast("list[object]", value)):
            found.extend(_raw_scanner_keys(nested, prefix=f"{prefix}[{index}]"))
    return found


def _assert_source_free(payload: dict[str, object], *, source: str) -> None:
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    text = json.dumps(payload, sort_keys=True)
    redacted = scan_and_redact(text, source)
    if redacted.matches:
        raise ValueError(f"{source}: output contains secret-like values")
