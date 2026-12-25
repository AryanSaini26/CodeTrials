"""Continuous refresh planner for the Production Pilot Runtime."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime
from importlib.util import find_spec
from pathlib import Path
from typing import cast

from codetrials.pilot.runtime_store import pilot_latest, public_safe
from codetrials.pilot.telemetry_normalizer import load_normalized, validate_normalized

SCHEMA_VERSION = "2.7"
DOWNSTREAM_TARGETS: tuple[str, ...] = (
    "enterprise",
    "gateway",
    "adr",
    "trust",
    "redteam",
    "intelligence",
)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _module_available(target: str) -> bool:
    return find_spec(f"codetrials.{target}") is not None


def _targets(targets: Iterable[str] | None = None) -> tuple[str, ...]:
    selected = tuple(targets or DOWNSTREAM_TARGETS)
    unknown = sorted(set(selected) - set(DOWNSTREAM_TARGETS))
    if unknown:
        raise ValueError(f"unknown refresh target(s): {', '.join(unknown)}")
    return selected


def build_refresh_plan(
    repo_root: Path,
    *,
    targets: Iterable[str] | None = None,
) -> dict[str, object]:
    """Build a source-free plan for refreshing downstream CodeTrials systems."""
    latest = pilot_latest(repo_root)
    selected = _targets(targets)
    normalized = latest / "normalized-telemetry.json"
    steps: list[dict[str, object]] = []
    for index, target in enumerate(selected, start=1):
        available = _module_available(target)
        action = {
            "enterprise": "write pilot refresh receipt",
            "gateway": "write pilot refresh receipt",
            "adr": "project pilot telemetry into ADR latest artifacts",
            "trust": "index pilot artifacts into Trust evidence",
            "redteam": "write pilot refresh receipt",
            "intelligence": "write pilot refresh receipt",
        }[target]
        steps.append({
            "step": index,
            "target": target,
            "optional": True,
            "available": available,
            "action": action,
            "inputs": [str(latest), str(normalized)],
            "outputs": [str(repo_root / ".codetrials" / target / "latest")],
            "state": "ready" if available else "optional_missing",
        })
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "pilot_refresh_plan",
        "plan_id": f"ctpilotrefresh_{_hash([str(repo_root), selected, _now()])[:20]}",
        "created_at": _now(),
        "state": "refresh_planned",
        "pilot_latest": str(latest),
        "normalized_telemetry": str(normalized),
        "target_count": len(steps),
        "steps": steps,
        "public_safe_summary": (
            f"refresh plan for {len(steps)} downstream target(s); source-free artifacts only"),
    }
    if not public_safe(plan):  # pragma: no cover - defensive
        raise ValueError("refresh plan contains forbidden private fields")
    return plan


def write_refresh_plan(
    repo_root: Path,
    out: Path,
    *,
    targets: Iterable[str] | None = None,
) -> dict[str, object]:
    plan = build_refresh_plan(repo_root, targets=targets)
    _write_json(out, plan)
    return plan


def _pilot_telemetry_projection(latest: Path) -> dict[str, object]:
    normalized = latest / "normalized-telemetry.json"
    if not normalized.is_file():
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "pilot_telemetry_projection",
            "source": "pilot",
            "present": False,
            "status": "missing",
            "event_count": 0,
            "source_counts": {},
            "risk_counts": {},
            "category_counts": {},
            "artifact_hash": _hash(None),
            "public_safe_summary": "pilot telemetry missing; downstream refresh recorded warning",
        }
    try:
        document = load_normalized(normalized)
        errors = validate_normalized(document)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "pilot_telemetry_projection",
            "source": "pilot",
            "present": False,
            "status": "malformed",
            "event_count": 0,
            "source_counts": {},
            "risk_counts": {},
            "category_counts": {},
            "artifact_hash": _hash(str(error)),
            "public_safe_summary": "pilot telemetry malformed; downstream refresh recorded warning",
        }
    if errors:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "pilot_telemetry_projection",
            "source": "pilot",
            "present": False,
            "status": "malformed",
            "event_count": 0,
            "source_counts": {},
            "risk_counts": {},
            "category_counts": {},
            "artifact_hash": _hash(errors),
            "public_safe_summary": "pilot telemetry validation failed; warning only",
        }
    events = cast(list[dict[str, object]], document.get("events", []) or [])
    risk_counts = Counter(str(event.get("risk_bucket", "unknown")) for event in events)
    category_counts = Counter(str(event.get("event_category", "unknown")) for event in events)
    source_counts = document.get("source_counts", {})
    projection: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "pilot_telemetry_projection",
        "source": "pilot",
        "present": True,
        "status": "present",
        "event_count": len(events),
        "source_counts": source_counts if isinstance(source_counts, dict) else {},
        "risk_counts": dict(sorted(risk_counts.items())),
        "category_counts": dict(sorted(category_counts.items())),
        "artifact_hash": _hash(document),
        "public_safe_summary": (
            f"pilot telemetry present: {len(events)} event(s), "
            f"{len(category_counts)} event categories"),
    }
    if not public_safe(projection):  # pragma: no cover - defensive
        projection["source_counts"] = {}
        projection["risk_counts"] = {}
        projection["category_counts"] = {}
        projection["redaction_applied"] = True
    return projection


def _refresh_receipt(target: str, projection: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "pilot_refresh_receipt",
        "target": target,
        "status": "refreshed",
        "pilot_telemetry_status": projection.get("status", "unknown"),
        "pilot_event_count": projection.get("event_count", 0),
        "artifact_hash": projection.get("artifact_hash", _hash(None)),
        "created_at": _now(),
        "public_safe_summary": (
            f"{target} refreshed from pilot telemetry projection; no source content stored"),
    }


def _refresh_adr(repo_root: Path, projection: dict[str, object]) -> dict[str, object]:
    out = repo_root / ".codetrials" / "adr" / "latest" / "pilot-telemetry.json"
    _write_json(out, projection)
    return {
        "target": "adr",
        "status": "refreshed" if projection.get("status") == "present" else "warning",
        "artifact": str(out),
        "summary": projection["public_safe_summary"],
    }


def _refresh_trust(repo_root: Path) -> dict[str, object]:
    from codetrials.trust.evidence import index_evidence

    base = repo_root / ".codetrials"
    index = index_evidence(repo_root, base)
    out = repo_root / ".codetrials" / "trust" / "latest" / "evidence-index.json"
    _write_json(out, index)
    source_systems = cast(list[str], index.get("source_systems", []) or [])
    status = "refreshed" if "pilot" in source_systems else "warning"
    return {
        "target": "trust",
        "status": status,
        "artifact": str(out),
        "summary": (
            f"indexed {index['evidence_count']} evidence item(s); "
            f"pilot {'present' if 'pilot' in source_systems else 'missing'}"),
    }


def _refresh_receipt_target(
    repo_root: Path,
    target: str,
    projection: dict[str, object],
) -> dict[str, object]:
    receipt = _refresh_receipt(target, projection)
    out = repo_root / ".codetrials" / target / "latest" / "pilot-refresh.json"
    _write_json(out, receipt)
    return {
        "target": target,
        "status": "refreshed",
        "artifact": str(out),
        "summary": receipt["public_safe_summary"],
    }


def refresh_once(
    repo_root: Path,
    *,
    out: Path | None = None,
    targets: Iterable[str] | None = None,
) -> dict[str, object]:
    """Run one refresh pass and persist downstream source-free artifacts."""
    selected = _targets(targets)
    plan = build_refresh_plan(repo_root, targets=selected)
    latest = pilot_latest(repo_root)
    projection = _pilot_telemetry_projection(latest)
    target_results: list[dict[str, object]] = []
    for target in selected:
        if not _module_available(target):
            target_results.append({
                "target": target,
                "status": "optional_warning",
                "artifact": "",
                "summary": f"{target} module unavailable; skipped without failing refresh",
            })
            continue
        if target == "adr":
            target_results.append(_refresh_adr(repo_root, projection))
        elif target == "trust":
            target_results.append(_refresh_trust(repo_root))
        else:
            target_results.append(_refresh_receipt_target(repo_root, target, projection))
    warnings = [item for item in target_results if str(item["status"]) != "refreshed"]
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "pilot_refresh_result",
        "created_at": _now(),
        "state": "refresh_warnings" if warnings else "refresh_complete",
        "plan_id": plan["plan_id"],
        "pilot_latest": str(latest),
        "target_count": len(target_results),
        "refreshed_count": len(target_results) - len(warnings),
        "warning_count": len(warnings),
        "targets": target_results,
        "public_safe_summary": (
            f"refreshed {len(target_results) - len(warnings)}/{len(target_results)} "
            "downstream target(s); warnings are optional"),
    }
    if not public_safe(result):  # pragma: no cover - defensive
        raise ValueError("refresh result contains forbidden private fields")
    if out is not None:
        _write_json(out, result)
    return result


def explain_refresh_result(result: dict[str, object]) -> str:
    """Render a concise human-readable explanation for a refresh result."""
    targets = cast(list[dict[str, object]], result.get("targets", []) or [])
    lines = [
        "# Production Pilot Runtime refresh",
        "",
        f"State: {result.get('state', 'unknown')}",
        f"Targets: {result.get('refreshed_count', 0)}/{result.get('target_count', 0)} refreshed",
        "",
        "Downstream results:",
    ]
    for item in targets:
        artifact = str(item.get("artifact", ""))
        suffix = f" — {artifact}" if artifact else ""
        lines.append(
            f"- {item.get('target', 'unknown')}: {item.get('status', 'unknown')}"
            f" ({item.get('summary', '')}){suffix}")
    if result.get("warning_count", 0):
        lines.extend([
            "",
            "Warnings are optional in observe-first pilot mode; fix missing downstream systems "
            "when you want deeper evidence.",
        ])
    return "\n".join(lines) + "\n"
