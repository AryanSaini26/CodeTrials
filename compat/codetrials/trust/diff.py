"""Trust Center diff (Phase 18).

Compares a previous trust snapshot to the current one and reports what changed: new assets,
resolved/new gaps, stale evidence, updated framework mappings, and score changes (bucketed).
Public-safe: categories and buckets only.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

DIFF_DIMENSIONS: tuple[str, ...] = (
    "new_agents",
    "new_tools",
    "new_mcp_servers",
    "new_controls",
    "resolved_gaps",
    "new_gaps",
    "stale_evidence",
    "updated_framework_mappings",
    "score_changes",
    "incident_changes",
)

_BUCKET_RANK = {"unknown": 0, "low": 1, "medium": 2, "high": 3}


def _gap_categories(snapshot: dict[str, object]) -> set[str]:
    gaps = cast("dict[str, object]", snapshot.get("gap-analysis.json", {}) or {})
    return {
        str(g.get("gap_category"))
        for g in cast("list[dict[str, object]]", gaps.get("gaps", []) or [])}


def _present_categories(snapshot: dict[str, object]) -> set[str]:
    inv = cast("dict[str, object]", snapshot.get("governance-inventory.json", {}) or {})
    return {
        str(i.get("category"))
        for i in cast("list[dict[str, object]]", inv.get("items", []) or [])
        if i.get("present")}


def _score_bucket(snapshot: dict[str, object]) -> str:
    score = cast("dict[str, object]", snapshot.get("trust-score.json", {}) or {})
    return str(score.get("overall_bucket", "unknown"))


def diff_trust(previous: dict[str, object], current: dict[str, object]) -> dict[str, object]:
    """Diff two trust snapshots (each a mapping of artifact-name -> artifact)."""
    prev_gaps = _gap_categories(previous)
    curr_gaps = _gap_categories(current)
    prev_present = _present_categories(previous)
    curr_present = _present_categories(current)
    prev_score = _score_bucket(previous)
    curr_score = _score_bucket(current)

    new_categories = curr_present - prev_present
    score_delta = _BUCKET_RANK.get(curr_score, 0) - _BUCKET_RANK.get(prev_score, 0)
    score_change = "improved" if score_delta > 0 else ("regressed" if score_delta < 0 else "same")

    diff: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_diff",
        "new_agents": ["agent"] if "agent" in new_categories else [],
        "new_tools": ["tool"] if "tool" in new_categories else [],
        "new_mcp_servers": ["mcp_server"] if "mcp_server" in new_categories else [],
        "new_controls": sorted(new_categories & {"control"}),
        "resolved_gaps": sorted(prev_gaps - curr_gaps),
        "new_gaps": sorted(curr_gaps - prev_gaps),
        "stale_evidence": sorted(g for g in curr_gaps if g == "stale_evidence"),
        "updated_framework_mappings": _framework_changed(previous, current),
        "score_changes": {"from": prev_score, "to": curr_score, "change": score_change},
        "incident_changes": _incident_changes(previous, current),
    }
    diff["diff_hash"] = hash_obj({k: v for k, v in diff.items() if k != "schema_version"})
    diff["diff_id"] = make_id("cttrustdiff", diff["diff_hash"])
    return diff


def _framework_changed(previous: dict[str, object], current: dict[str, object]) -> list[str]:
    prev = cast("dict[str, object]", previous.get("framework-map.json", {}) or {})
    curr = cast("dict[str, object]", current.get("framework-map.json", {}) or {})
    if prev.get("state") != curr.get("state") and curr.get("framework_id"):
        return [str(curr.get("framework_id"))]
    return []


def _incident_changes(previous: dict[str, object], current: dict[str, object]) -> str:
    prev = cast("dict[str, object]", previous.get("gap-analysis.json", {}) or {})
    curr = cast("dict[str, object]", current.get("gap-analysis.json", {}) or {})
    prev_count = int(cast("int", prev.get("gap_count", 0)))
    curr_count = int(cast("int", curr.get("gap_count", 0)))
    if curr_count < prev_count:
        return "reduced"
    if curr_count > prev_count:
        return "increased"
    return "same"


def render_diff_html(diff: dict[str, object]) -> str:
    import html

    rows = ""
    for dimension in DIFF_DIMENSIONS:
        value = diff.get(dimension)
        rows += (f"<tr><td>{html.escape(dimension)}</td>"
                 f"<td>{html.escape(str(value))}</td></tr>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials trust diff</title></head><body>"
        "<h1>Trust Center diff</h1>"
        "<table border='1' cellpadding='6'><tr><th>Dimension</th><th>Change</th></tr>"
        f"{rows}</table></body></html>\n")
