"""Core ADR detection engine (Phase 12).

Runs a validated detection pack against normalized agent sessions and emits detection results with
confidence buckets and a session risk state. Deterministic and signal-based; observe-only packs
suppress response actions in the emitted results.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id
from codetrials.adr.detections import catalog, confidence_for, matches
from codetrials.adr.reasons import (
    session_state_for_severity,
    severity_rank,
    worst_session_state,
)

SCHEMA_VERSION = "1.0"


def _min_severity_ok(severity: str, threshold: str) -> bool:
    return severity_rank(severity) >= severity_rank(threshold)


def detect_session(session: dict[str, object], pack: dict[str, object]) -> dict[str, object]:
    """Run a pack against a single session, returning that session's detection result."""
    signals = set(cast("list[str]", session.get("signals", []) or []))
    enabled = set(cast("list[str]", pack.get("detections", []) or []))
    threshold = str(pack.get("min_severity", "low"))
    emit_responses = bool(pack.get("emit_responses", True))
    specs = {spec.name: spec for spec in catalog()}

    detections: list[dict[str, object]] = []
    session_states: list[str] = []
    for name in sorted(enabled):
        spec = specs.get(name)
        if spec is None or not matches(spec, signals):
            continue
        if not _min_severity_ok(spec.severity, threshold):
            continue
        responses = list(spec.expected_response_actions) if emit_responses else []
        detections.append({
            "detection_id": spec.detection_id,
            "name": spec.name,
            "detection_category": spec.detection_category,
            "severity": spec.severity,
            "confidence": confidence_for(spec, signals),
            "matched_signals": sorted(set(spec.required_signals) & signals),
            "expected_response_actions": responses,
            "public_safe_summary": f"{spec.name} fired ({spec.severity})",
        })
        session_states.append(session_state_for_severity(spec.severity))

    session_state = (
        worst_session_state(tuple(session_states)) if session_states else "session_clean")
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "session_id": session.get("session_id"),
        "public_safe_summary": str(session.get("public_safe_summary", "")).split(":", 1)[0],
        "session_state": session_state,
        "detection_count": len(detections),
        "detections": detections,
    }
    return result


def run_detections(
    sessions: list[dict[str, object]], pack: dict[str, object]
) -> dict[str, object]:
    """Run a pack against all sessions, returning an aggregate detection-results artifact."""
    results = [detect_session(session, pack) for session in sessions]
    state_counts: dict[str, int] = {}
    total_detections = 0
    for result in results:
        state = str(result.get("session_state", "session_clean"))
        state_counts[state] = state_counts.get(state, 0) + 1
        total_detections += int(cast("int", result.get("detection_count", 0)))
    overall = worst_session_state(
        tuple(str(r.get("session_state")) for r in results)) if results else "session_clean"
    artifact: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_detection_results",
        "state": "adr_detection_complete",
        "pack_profile": pack.get("profile"),
        "pack_id": pack.get("pack_id"),
        "session_count": len(sessions),
        "detection_total": total_detections,
        "overall_session_state": overall,
        "session_state_counts": state_counts,
        "results": results,
    }
    artifact["results_hash"] = hash_obj(results)
    artifact["detection_run_id"] = make_id("ctadrdet", artifact["results_hash"])
    # Public-safe guarantee.
    if find_forbidden_keys(artifact):  # pragma: no cover - defensive
        artifact["results"] = []
        artifact["redaction_applied"] = True
    return artifact


def explain_results(artifact: dict[str, object]) -> dict[str, object]:
    results = cast("list[dict[str, object]]", artifact.get("results", []) or [])
    by_category: dict[str, int] = {}
    for result in results:
        for detection in cast("list[dict[str, object]]", result.get("detections", []) or []):
            category = str(detection.get("detection_category"))
            by_category[category] = by_category.get(category, 0) + 1
    return {
        "overall_session_state": artifact.get("overall_session_state"),
        "session_count": artifact.get("session_count"),
        "detection_total": artifact.get("detection_total"),
        "by_category": by_category,
    }
