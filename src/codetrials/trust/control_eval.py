"""Trust control evaluation (Phase 8).

Evaluates each governance control against the indexed evidence (and optional freshness report).
Missing evidence yields missing/partial status; stale evidence is represented honestly. Public-safe:
statuses, buckets, hashes, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import find_forbidden_keys, hash_obj, make_id
from codetrials.trust.controls import ControlSpec, catalog, get_control

SCHEMA_VERSION = "1.0"


def _evidence_map(index: dict[str, object]) -> dict[tuple[str, str], list[dict[str, object]]]:
    result: dict[tuple[str, str], list[dict[str, object]]] = {}
    entries = index.get("entries", [])
    if not isinstance(entries, list):
        return result
    for raw in cast("list[object]", entries):
        if not isinstance(raw, dict):
            continue
        entry = cast("dict[str, object]", raw)
        key = (str(entry.get("source_system")), str(entry.get("evidence_category")))
        result.setdefault(key, []).append(entry)
    return result


def _freshness_map(freshness: dict[str, object] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in cast("list[object]", (freshness or {}).get("results", []) or []):
        if isinstance(raw, dict):
            result = cast("dict[str, object]", raw)
            out[str(result.get("evidence_id"))] = str(result.get("freshness_bucket"))
    return out


def _evaluate_one(
    spec: ControlSpec,
    evidence: dict[tuple[str, str], list[dict[str, object]]],
    freshness: dict[str, str],
) -> dict[str, object]:
    matched_any = False
    valid_fresh = False
    valid_any = False
    stale_only = False
    evidence_hashes: list[str] = []
    for source, category in spec.evidence_requirements:
        entries = evidence.get((source, category), [])
        if not entries:
            continue
        matched_any = True
        for entry in entries:
            evidence_hashes.append(str(entry.get("artifact_hash")))
            proof_ok = category != "proof" or entry.get("proof_status") == "valid"
            bucket = freshness.get(str(entry.get("evidence_id")),
                                   str(entry.get("freshness_bucket", "unknown")))
            if proof_ok:
                valid_any = True
                if bucket in ("fresh", "current"):
                    valid_fresh = True
                elif bucket == "stale":
                    stale_only = True

    if not matched_any:
        status, coverage = "missing", "unknown"
    elif valid_fresh:
        status, coverage = "satisfied", "high"
    elif valid_any and stale_only:
        status, coverage = "stale", "medium"
    elif valid_any:
        status, coverage = "satisfied", "high"
    else:
        status, coverage = "partial", "low"

    reason_codes: list[str] = []
    limitations: list[str] = []
    if status == "missing":
        reason_codes.append("TRUST_EVIDENCE_MISSING")
        limitations.append("No evidence found for this control.")
    elif status == "stale":
        reason_codes.append("TRUST_EVIDENCE_STALE")
        limitations.append("Evidence exists but is stale.")
    elif status == "partial":
        reason_codes.append("TRUST_CONTROL_GAP")
        limitations.append("Evidence present but not verifiable.")

    return {
        "control_id": spec.control_id,
        "status": status,
        "coverage_bucket": coverage,
        "freshness_bucket": "fresh" if valid_fresh else ("stale" if stale_only else "unknown"),
        "evidence_hashes": sorted(set(evidence_hashes))[:8],
        "reason_codes": reason_codes,
        "limitations": limitations,
    }


def evaluate_controls(
    index: dict[str, object], freshness: dict[str, object] | None = None
) -> dict[str, object]:
    """Evaluate every control against the evidence index."""
    evidence = _evidence_map(index)
    fresh = _freshness_map(freshness)
    results = [_evaluate_one(spec, evidence, fresh) for spec in catalog()]
    status_counts: dict[str, int] = {}
    for result in results:
        status = str(result["status"])
        status_counts[status] = status_counts.get(status, 0) + 1
    state = "trust_controls_mapped"
    if status_counts.get("missing") or status_counts.get("partial"):
        state = "trust_controls_gap"
    artifact: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_control_evaluation",
        "state": state,
        "control_count": len(results),
        "status_counts": status_counts,
        "results": results,
    }
    artifact["evaluation_hash"] = hash_obj(results)
    artifact["evaluation_id"] = make_id("cttrusteval", artifact["evaluation_hash"])
    if find_forbidden_keys(artifact):  # pragma: no cover - defensive
        artifact["results"] = []
        artifact["redaction_applied"] = True
    return artifact


def evaluate_single(
    control_id: str, index: dict[str, object], freshness: dict[str, object] | None = None
) -> dict[str, object] | None:
    spec = get_control(control_id)
    if spec is None:
        return None
    return _evaluate_one(spec, _evidence_map(index), _freshness_map(freshness))


def explain_evaluation(artifact: dict[str, object]) -> dict[str, object]:
    results = cast("list[dict[str, object]]", artifact.get("results", []) or [])
    return {
        "state": artifact.get("state"),
        "control_count": artifact.get("control_count"),
        "status_counts": artifact.get("status_counts"),
        "gap_controls": sorted(
            str(r.get("control_id")) for r in results
            if r.get("status") in ("missing", "partial")),
        "forbidden_keys": find_forbidden_keys(artifact),
    }


def render_evaluation_html(artifact: dict[str, object]) -> str:
    import html

    results = cast("list[dict[str, object]]", artifact.get("results", []) or [])
    rows = "".join(
        f"<tr><td>{html.escape(str(r.get('control_id')))}</td>"
        f"<td>{html.escape(str(r.get('status')))}</td>"
        f"<td>{html.escape(str(r.get('coverage_bucket')))}</td></tr>"
        for r in results)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials control evaluation</title></head><body>"
        "<h1>AI-agent control evaluation</h1>"
        f"<p>State: {html.escape(str(artifact.get('state')))}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Control</th><th>Status</th><th>Coverage</th></tr>"
        f"{rows}</table>"
        "<p><em>Governance controls, not compliance certifications. Public-safe.</em></p>"
        "</body></html>\n")
