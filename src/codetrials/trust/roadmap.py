"""Trust remediation roadmap (Phase 14).

Turns governance gaps into a 7/30/60/90-day action plan, prioritized by severity, with linked
CodeTrials commands. Public-safe: categories, buckets, and command hints only.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

ROADMAP_SECTIONS: tuple[str, ...] = (
    "next_7_days",
    "next_30_days",
    "next_60_days",
    "next_90_days",
    "owners_needed",
    "evidence_to_collect",
    "policies_to_update",
    "controls_to_enable",
)


def generate_roadmap(gap_analysis: dict[str, object]) -> dict[str, object]:
    """Generate a remediation roadmap from a gap analysis."""
    gaps = cast("list[dict[str, object]]", gap_analysis.get("gaps", []) or [])
    sections: dict[str, list[str]] = {section: [] for section in ROADMAP_SECTIONS}
    for gap in gaps:
        severity = str(gap.get("severity"))
        remediation = str(gap.get("recommended_remediation"))
        category = str(gap.get("gap_category"))
        item = f"{category}: {remediation}"
        if severity in ("critical", "high"):
            sections["next_7_days"].append(item)
            sections["next_30_days"].append(item)
        elif severity == "medium":
            sections["next_30_days"].append(item)
            sections["next_60_days"].append(item)
        else:
            sections["next_90_days"].append(item)
        sections["evidence_to_collect"].append(str(gap.get("missing_evidence")))
        sections["controls_to_enable"].append(str(gap.get("control_id")))
        if "owner" in category:
            sections["owners_needed"].append(category)
        if "policy" in category or "dataflow" in category:
            sections["policies_to_update"].append(category)

    for section in sections:
        sections[section] = sorted(set(sections[section]))

    roadmap: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_governance_roadmap",
        "gap_count": len(gaps),
        "sections": sections,
    }
    roadmap["roadmap_hash"] = hash_obj(sections)
    roadmap["roadmap_id"] = make_id("cttrustroad", roadmap["roadmap_hash"])
    return roadmap


def render_roadmap_html(roadmap: dict[str, object]) -> str:
    import html

    sections = cast("dict[str, list[str]]", roadmap.get("sections", {}) or {})
    blocks = ""
    for section in ROADMAP_SECTIONS:
        items = sections.get(section, [])
        lis = "".join(f"<li>{html.escape(str(i))}</li>" for i in items) or "<li>none</li>"
        blocks += f"<h2>{html.escape(section)}</h2><ul>{lis}</ul>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials governance roadmap</title></head><body>"
        "<h1>AI-agent governance roadmap</h1>"
        f"<p>{roadmap.get('gap_count')} gap(s) prioritized by severity.</p>"
        f"{blocks}</body></html>\n")
