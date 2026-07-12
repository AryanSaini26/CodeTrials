"""Agentic context linker (Phase 5).

Links a change to existing source-free CodeTrials artifacts — Sensor traces, Gateway decisions,
MCP/tool posture, ADR incidents, Trust gaps, Red Team results — and summarizes them as buckets and
linked artifact hashes. Missing optional systems become warnings, not hard failures. No private data
is stored.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, sha

SCHEMA_VERSION = "1.0"

Artifacts = dict[str, dict[str, object]]

# area -> filenames to read from ``.codetrials/<area>/latest``.
_AREA_FILES: dict[str, tuple[str, ...]] = {
    "sensor": ("sensor-event-store.jsonl", "mcp-auth-check.json", "sensor-proof.json"),
    "gateway": ("call-decision.json", "gateway-proof.json"),
    "adr": ("adr-incidents.json", "adr-proof.json"),
    "trust": ("gap-analysis.json", "trust-proof.json"),
    "redteam": ("security-score.json", "redteam-proof.json"),
}


def _load_file(path: Path) -> object | None:
    if not path.is_file():
        return None
    if path.suffix in (".jsonl", ".yaml", ".yml", ".md", ".html"):
        return path.read_text(encoding="utf-8")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def load_area_files(base: Path) -> tuple[Artifacts, list[str]]:
    """Load linkable artifacts from a ``.codetrials`` directory. Returns (files, warnings)."""
    area_files: Artifacts = {}
    warnings: list[str] = []
    for area, names in _AREA_FILES.items():
        area_dir = base / area / "latest"
        if not area_dir.is_dir():
            warnings.append(f"{area} artifacts missing")
            continue
        loaded: dict[str, object] = {}
        for name in names:
            value = _load_file(area_dir / name)
            if value is not None:
                loaded[name] = value
        if loaded:
            area_files[area] = loaded
        else:
            warnings.append(f"{area} artifacts missing")
    return area_files, warnings


def _proof_id(area_files: Artifacts, area: str, filename: str) -> str | None:
    proof = area_files.get(area, {}).get(filename)
    if isinstance(proof, dict):
        value = cast("dict[str, object]", proof).get("proof_id")
        if value:
            return str(value)
    return None


def _sensor_summary(area_files: Artifacts) -> dict[str, object]:
    sensor = area_files.get("sensor", {})
    store = sensor.get("sensor-event-store.jsonl")
    sessions: set[str] = set()
    traces: set[str] = set()
    tools: set[str] = set()
    permissions: set[str] = set()
    if isinstance(store, str):
        for line in store.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            event = cast("dict[str, object]", record).get("event") if isinstance(
                record, dict) else None
            if isinstance(event, dict):
                data = cast("dict[str, object]", event)
                sessions.add(str(data.get("session_hash", "")))
                traces.add(str(data.get("trace_id", "")))
                tools.add(str(data.get("tool_category", "unknown")))
                permissions.add(str(data.get("permission_category", "unknown")))
    mcp = sensor.get("mcp-auth-check.json")
    mcp_posture = "unknown"
    if isinstance(mcp, dict):
        mcp_posture = str(cast("dict[str, object]", mcp).get("risk_bucket", "unknown"))
    return {
        "session_hashes": sorted(h for h in sessions if h),
        "trace_hashes": sorted(t for t in traces if t),
        "tool_categories": sorted(t for t in tools if t and t != "unknown") or ["unknown"],
        "permission_categories": sorted(
            p for p in permissions if p and p != "unknown") or ["unknown"],
        "mcp_posture_bucket": mcp_posture,
    }


def _gateway_bucket(area_files: Artifacts) -> str:
    decision = area_files.get("gateway", {}).get("call-decision.json")
    if isinstance(decision, dict):
        return str(cast("dict[str, object]", decision).get("decision_category", "unknown"))
    return "unknown" if "gateway" in area_files else "missing"


def _adr_bucket(area_files: Artifacts) -> str:
    incidents = area_files.get("adr", {}).get("adr-incidents.json")
    if isinstance(incidents, dict):
        items = cast("dict[str, object]", incidents).get("incidents")
        if isinstance(items, list) and items:
            severities = [
                str(cast("dict[str, object]", i).get("severity", "unknown"))
                for i in cast("list[object]", items) if isinstance(i, dict)]
            if "critical" in severities:
                return "critical"
            if "high" in severities:
                return "high"
            return "present"
        return "none"
    return "missing"


def _trust_bucket(area_files: Artifacts) -> str:
    gaps = area_files.get("trust", {}).get("gap-analysis.json")
    if isinstance(gaps, dict):
        items = cast("dict[str, object]", gaps).get("gaps")
        if isinstance(items, list) and items:
            severities = [
                str(cast("dict[str, object]", g).get("severity", "unknown"))
                for g in cast("list[object]", items) if isinstance(g, dict)]
            return "critical" if "critical" in severities else "present"
        return "none"
    return "missing"


def link_context(area_files: Artifacts, *, change_hash: str = "", warnings: list[str] | None = None,
                 ) -> dict[str, object]:
    """Build the agentic context summary from linked area artifacts."""
    sensor = _sensor_summary(area_files)
    hashes = [
        h for h in (
            _proof_id(area_files, "sensor", "sensor-proof.json"),
            _proof_id(area_files, "gateway", "gateway-proof.json"),
            _proof_id(area_files, "adr", "adr-proof.json"),
            _proof_id(area_files, "trust", "trust-proof.json"),
            _proof_id(area_files, "redteam", "redteam-proof.json"),
        ) if h]
    linked = len(area_files)
    context: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "change_hash": change_hash or sha("change:unknown"),
        "session_hashes": sensor["session_hashes"],
        "trace_hashes": sensor["trace_hashes"],
        "tool_categories": sensor["tool_categories"],
        "permission_categories": sensor["permission_categories"],
        "mcp_posture_bucket": sensor["mcp_posture_bucket"],
        "gateway_decision_bucket": _gateway_bucket(area_files),
        "adr_detection_bucket": _adr_bucket(area_files),
        "trust_gap_bucket": _trust_bucket(area_files),
        "redteam_validation_bucket": "present" if "redteam" in area_files else "missing",
        "evidence_freshness_bucket": "current" if linked else "unknown",
        "linked_artifact_hashes": sorted(set(hashes)),
        "linked_area_count": linked,
        "warnings": warnings or [],
        "state": "change_requires_review" if linked else "change_context_missing",
        "reason_code": "CHANGE_CONTEXT_LINKED" if linked else "CHANGE_CONTEXT_MISSING",
    }
    if find_forbidden_keys(context):
        context["reason_code"] = "CHANGE_PRIVACY_VIOLATION"
    return context


def link_from_base(base: Path, *, change_hash: str = "") -> dict[str, object]:
    area_files, warnings = load_area_files(base)
    return link_context(area_files, change_hash=change_hash, warnings=warnings)


def explain_context(context: object) -> str:
    if not isinstance(context, dict):
        return "Agentic context: unknown."
    data = cast("dict[str, object]", context)
    return (
        f"Agentic context: {data.get('linked_area_count', 0)} area(s) linked; "
        f"MCP posture {data.get('mcp_posture_bucket', 'unknown')}, gateway "
        f"{data.get('gateway_decision_bucket', 'unknown')}, ADR "
        f"{data.get('adr_detection_bucket', 'unknown')}, trust gap "
        f"{data.get('trust_gap_bucket', 'unknown')}. "
        f"{len(cast('list[object]', data.get('warnings', [])))} warning(s). Buckets only."
    )
