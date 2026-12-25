"""Trust governance inventory (Phase 5).

Builds a canonical, category-level governance inventory from the evidence index. The inventory is
public-safe: it reports *which categories of governance assets have evidence* and a coverage bucket
per category — never individual asset names, paths, or identities. Unknown assets are represented
honestly.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import find_forbidden_keys, hash_obj, make_id
from codetrials.trust.reasons import INVENTORY_CATEGORIES

SCHEMA_VERSION = "1.0"

# Inventory category -> the source systems whose evidence backs it.
_CATEGORY_SOURCES: dict[str, tuple[str, ...]] = {
    "agent": ("gateway", "enterprise", "agentops"),
    "tool": ("gateway", "enterprise"),
    "mcp_server": ("gateway", "enterprise"),
    "skill_package": ("skillchain",),
    "workgraph": ("workgraph",),
    "github_integration": ("enterprise", "adr"),
    "ci_workflow": ("enterprise", "adr"),
    "credential_scope": ("gateway",),
    "data_label": ("gateway", "enterprise"),
    "policy": ("gateway", "enterprise", "redteam"),
    "control": ("gateway", "enterprise", "adr"),
    "incident": ("adr", "workgraph"),
    "redteam_suite": ("redteam",),
    "adr_detection": ("adr",),
    "audit_log": ("enterprise",),
    "proof": ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph", "agentops"),
}


def _coverage_bucket(present_sources: set[str], valid_proof_sources: set[str],
                     expected: tuple[str, ...]) -> str:
    if not present_sources:
        return "unknown"
    if valid_proof_sources & set(expected):
        return "high"
    if len(present_sources & set(expected)) >= max(1, len(expected) // 2):
        return "medium"
    return "low"


def build_inventory(evidence_index: dict[str, object]) -> dict[str, object]:
    """Build a public-safe governance inventory from an evidence index."""
    entries_raw = evidence_index.get("entries", [])
    raw_list = cast("list[object]", entries_raw) if isinstance(entries_raw, list) else []
    entries = [cast("dict[str, object]", e) for e in raw_list if isinstance(e, dict)]
    sources_present: dict[str, set[str]] = {}
    valid_proof_sources: set[str] = set()
    hashes_by_source: dict[str, list[str]] = {}
    for entry in entries:
        source = str(entry.get("source_system"))
        sources_present.setdefault(source, set()).add(str(entry.get("evidence_category")))
        hashes_by_source.setdefault(source, []).append(str(entry.get("artifact_hash")))
        if entry.get("evidence_category") == "proof" and entry.get("proof_status") == "valid":
            valid_proof_sources.add(source)

    present_source_names = set(sources_present)
    items: list[dict[str, object]] = []
    present_count = 0
    for category in INVENTORY_CATEGORIES:
        if category == "unknown":
            continue
        expected = _CATEGORY_SOURCES.get(category, ())
        backing = present_source_names & set(expected)
        coverage = _coverage_bucket(backing, valid_proof_sources, expected)
        present = bool(backing)
        present_count += 1 if present else 0
        evidence_hashes: list[str] = []
        for source in sorted(backing):
            evidence_hashes.extend(hashes_by_source.get(source, [])[:4])
        items.append({
            "category": category,
            "present": present,
            "coverage_bucket": coverage,
            "evidence_source_systems": sorted(backing),
            "evidence_hashes": evidence_hashes[:8],
        })

    # Unknown assets: sources with evidence not attributable to a known category source.
    unknown_present = "unknown" in present_source_names
    items.append({
        "category": "unknown",
        "present": unknown_present,
        "coverage_bucket": "unknown" if unknown_present else "high",
        "evidence_source_systems": ["unknown"] if unknown_present else [],
        "evidence_hashes": [],
    })

    known = len(INVENTORY_CATEGORIES) - 1
    state = "trust_inventory_complete" if present_count == known else "trust_inventory_partial"
    inventory: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_governance_inventory",
        "state": state,
        "category_count": len(INVENTORY_CATEGORIES),
        "present_count": present_count,
        "items": items,
        "reason_codes": [] if state == "trust_inventory_complete" else ["TRUST_INVENTORY_PARTIAL"],
    }
    inventory["inventory_hash"] = hash_obj(items)
    inventory["inventory_id"] = make_id("cttrustinv", inventory["inventory_hash"])
    if find_forbidden_keys(inventory):  # pragma: no cover - defensive
        inventory["items"] = []
        inventory["redaction_applied"] = True
    return inventory


def explain_inventory(inventory: dict[str, object]) -> dict[str, object]:
    items = cast("list[dict[str, object]]", inventory.get("items", []) or [])
    by_coverage: dict[str, int] = {}
    for item in items:
        bucket = str(item.get("coverage_bucket"))
        by_coverage[bucket] = by_coverage.get(bucket, 0) + 1
    return {
        "state": inventory.get("state"),
        "present_count": inventory.get("present_count"),
        "category_count": inventory.get("category_count"),
        "by_coverage": by_coverage,
        "forbidden_keys": find_forbidden_keys(inventory),
    }


def render_inventory_html(inventory: dict[str, object]) -> str:
    import html

    items = cast("list[dict[str, object]]", inventory.get("items", []) or [])
    rows = "".join(
        f"<tr><td>{html.escape(str(i.get('category')))}</td>"
        f"<td>{'yes' if i.get('present') else 'no'}</td>"
        f"<td>{html.escape(str(i.get('coverage_bucket')))}</td></tr>"
        for i in items)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials governance inventory</title></head><body>"
        "<h1>AI-agent governance inventory</h1>"
        f"<p>State: {html.escape(str(inventory.get('state')))} · "
        f"{inventory.get('present_count')}/{inventory.get('category_count')} categories "
        "present.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Category</th><th>Present</th><th>Coverage</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe: category-level coverage only; no asset names or identities.</em></p>"
        "</body></html>\n")
