"""Source-free agentic exposure reports and GitHub artifacts (Phase 13).

Renders the exposure result into an executive Markdown/HTML report, a PR comment, and a CI check
artifact. Everything is source-free: exposure/blast-radius/risk buckets, choke-point and remediation
categories, proof status, reason codes, and artifact hashes only. No source, graph internals, names,
URLs, repo names, paths, or secrets.
"""

from __future__ import annotations

import html
import json
from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

SUMMARY_ARTIFACTS: dict[str, str] = {
    "graph": "exposure-graph.json",
    "paths": "exposure-paths.json",
    "blast_radius": "blast-radius-simulation.json",
    "chokepoints": "control-chokepoints.json",
    "policy": "counterfactual-policy-result.json",
    "scorecard": "exposure-scorecard.json",
    "remediation": "exposure-remediation-plan.json",
    "proof": "agentic-exposure-proof.json",
}

REQUIRED_KEYS: tuple[str, ...] = ("graph", "scorecard")

LIMITATIONS: tuple[str, ...] = (
    "reports_are_source_free_and_use_hashes_buckets_categories_and_reason_codes_only",
    "simulations_are_safe_deterministic_and_non_exploitative_no_live_systems",
    "shows_recorded_exposure_evidence_not_global_runtime_safety",
    "remediation_is_dry_run_and_does_not_change_real_systems",
)


def _get(artifact: object, key: str, default: str = "unknown") -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value is not None:
            return str(value)
    return default


def _executive_summary(overall: str, blast: str, proof_status: str, missing: list[str]) -> str:
    if missing:
        return (
            "Exposure evidence is partial; build the missing source-free artifacts before relying "
            "on the exposure result.")
    if overall in ("critical", "high") or blast in ("critical", "high"):
        return (
            "This agent's exposure is elevated: reachable high-risk paths exist and controls "
            "should be tightened at the recommended choke points before the blast radius is "
            "realized.")
    if proof_status == "exposure_proof_valid":
        return (
            "Exposure is low with signed evidence: the reachable paths are gated or blocked and "
            "the result is provable.")
    return "Exposure evidence is available with review warnings."


def _next_actions(overall: str, top_choke: str, proof_status: str, missing: list[str]) -> list[str]:
    actions: list[str] = []
    if missing:
        actions.append("Build the missing source-free exposure artifacts.")
    if top_choke and top_choke != "none":
        actions.append(f"Apply the top control choke point: {top_choke} (dry-run recommendation).")
    if overall in ("high", "critical"):
        actions.append("Reduce agent/tool/credential scope and require approval on risky paths.")
    else:
        actions.append("Keep monitoring reachable paths and control coverage.")
    if proof_status != "exposure_proof_valid":
        actions.append("Regenerate and verify the agentic exposure proof.")
    return actions


def build_report(artifacts: dict[str, object], *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free exposure report from a key -> artifact mapping."""
    missing = [key for key in REQUIRED_KEYS if not isinstance(artifacts.get(key), dict)]
    scorecard = artifacts.get("scorecard")
    blast = artifacts.get("blast_radius")
    proof = artifacts.get("proof")
    chokepoints = artifacts.get("chokepoints")

    overall = _get(scorecard, "overall_exposure_bucket", "unknown")
    blast_bucket = _get(blast, "blast_radius_bucket", "unknown")
    proof_status = _get(proof, "proof_status", "exposure_proof_invalid")
    top_choke = _get(chokepoints, "top_choke_point_category", "none")

    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "report_status": "partial" if missing else "ready",
        "executive_summary": _executive_summary(overall, blast_bucket, proof_status, missing),
        "overall_exposure_bucket": overall,
        "graph_summary": {
            "node_count": _get(artifacts.get("graph"), "node_count", "0"),
            "edge_count": _get(artifacts.get("graph"), "edge_count", "0"),
        },
        "paths_summary": {
            "path_count": _get(artifacts.get("paths"), "path_count", "0"),
            "worst_path_risk_bucket": _get(
                artifacts.get("paths"), "worst_path_risk_bucket", "low"),
        },
        "blast_radius_summary": {
            "scenario": _get(blast, "scenario", "unknown"),
            "blast_radius_bucket": blast_bucket,
        },
        "chokepoint_summary": {
            "top_choke_point_category": top_choke,
            "chokepoint_count": _get(chokepoints, "chokepoint_count", "0"),
        },
        "policy_summary": {
            "direction": _get(artifacts.get("policy"), "direction", "unknown"),
            "after_blast_radius_bucket": _get(
                artifacts.get("policy"), "after_blast_radius_bucket", "unknown"),
        },
        "remediation_summary": {
            "action_count": _get(artifacts.get("remediation"), "action_count", "0"),
        },
        "proof_summary": {
            "proof_status": proof_status,
            "evidence_bundle_hash": _get(proof, "evidence_bundle_hash"),
        },
        "next_actions": _next_actions(overall, top_choke, proof_status, missing),
        "missing_artifacts": missing,
        "limitations": list(LIMITATIONS),
        "reason_codes": ["EXPOSURE_REPORT_READY"],
        "reason_code": "EXPOSURE_REPORT_READY",
    }
    report["artifact_hash"] = hash_obj(report)
    if find_forbidden_keys(report):
        report["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return report


def build_report_from_store(repo_root: object, *, label: str = "local_demo") -> dict[str, object]:
    """Load stored latest exposure artifacts and build the report."""
    from pathlib import Path

    from codetrials.exposure.store import load_latest

    root = repo_root if isinstance(repo_root, Path) else Path(str(repo_root))
    artifacts: dict[str, object] = {}
    for key, name in SUMMARY_ARTIFACTS.items():
        payload = load_latest(root, name)
        if isinstance(payload, dict):
            artifacts[key] = cast("dict[str, object]", payload)
    return build_report(artifacts, label=label)


def _md_dict(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""
    data = cast("dict[str, object]", payload)
    return "\n".join(f"- `{key}`: `{value}`" for key, value in data.items())


def render_markdown(report: dict[str, object]) -> str:
    lines = [
        "# Agentic Exposure Report",
        "",
        f"Status: `{report.get('report_status', 'unknown')}`",
        f"Overall exposure: `{report.get('overall_exposure_bucket', 'unknown')}`",
        f"Proof status: `{_get(report.get('proof_summary'), 'proof_status')}`",
        "",
        "## Executive summary",
        "",
        str(report.get("executive_summary", "")),
        "",
        "## Exposure graph",
        "",
        _md_dict(report.get("graph_summary")),
        "",
        "## Top exposure paths",
        "",
        _md_dict(report.get("paths_summary")),
        "",
        "## Blast-radius simulation",
        "",
        _md_dict(report.get("blast_radius_summary")),
        "",
        "## Control choke points",
        "",
        _md_dict(report.get("chokepoint_summary")),
        "",
        "## Counterfactual policy simulation",
        "",
        _md_dict(report.get("policy_summary")),
        "",
        "## Remediation plan (dry-run)",
        "",
        _md_dict(report.get("remediation_summary")),
        "",
        "## Proof",
        "",
        _md_dict(report.get("proof_summary")),
        "",
        "## Next actions",
        "",
        *[f"- {action}" for action in cast("list[object]", report.get("next_actions", []))],
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in cast("list[object]", report.get("limitations", []))],
        "",
    ]
    return "\n".join(lines)


def render_html(report: dict[str, object]) -> str:
    sections = [
        ("Exposure graph", report.get("graph_summary")),
        ("Top exposure paths", report.get("paths_summary")),
        ("Blast-radius simulation", report.get("blast_radius_summary")),
        ("Control choke points", report.get("chokepoint_summary")),
        ("Counterfactual policy simulation", report.get("policy_summary")),
        ("Remediation plan (dry-run)", report.get("remediation_summary")),
        ("Proof", report.get("proof_summary")),
    ]
    return "\n".join([
        "<!doctype html>",
        "<html><head><meta charset='utf-8'>",
        "<title>Agentic Exposure Report</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.5}"
        "section{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}"
        "code{background:#f6f8fa;padding:.1rem .25rem;border-radius:4px}</style>",
        "</head><body>",
        "<h1>Agentic Exposure Report</h1>",
        f"<p><strong>Status:</strong> <code>{html.escape(str(report.get('report_status')))}</code>"
        f" · <strong>Overall exposure:</strong> "
        f"<code>{html.escape(str(report.get('overall_exposure_bucket')))}</code></p>",
        f"<p>{html.escape(str(report.get('executive_summary', '')))}</p>",
        *[
            "<section><h2>" + html.escape(title) + "</h2><pre>"
            + html.escape(json.dumps(data, indent=2, sort_keys=True))
            + "</pre></section>"
            for title, data in sections
        ],
        "<section><h2>Next actions</h2><ul>",
        *[f"<li>{html.escape(str(a))}</li>"
          for a in cast("list[object]", report.get("next_actions", []))],
        "</ul></section>",
        "</body></html>",
    ])


def build_pr_comment(report: dict[str, object]) -> str:
    blast = cast("dict[str, object]", report.get("blast_radius_summary", {}))
    choke = cast("dict[str, object]", report.get("chokepoint_summary", {}))
    lines = [
        "## Agentic Exposure",
        "",
        f"- Status: `{report.get('report_status', 'unknown')}`",
        f"- Overall exposure: `{report.get('overall_exposure_bucket', 'unknown')}`",
        f"- Blast radius: `{blast.get('blast_radius_bucket', 'unknown')}`",
        f"- Top choke point: `{choke.get('top_choke_point_category', 'none')}`",
        f"- Proof: `{_get(report.get('proof_summary'), 'proof_status')}`",
        "",
        "### Next actions",
        "",
        *[f"- {a}" for a in cast("list[object]", report.get("next_actions", []))],
        "",
        "_Source-free: hashes, buckets, categories, and reason codes only. Simulations are safe "
        "and non-exploitative; remediation is dry-run and never changes real systems._",
        "",
    ]
    return "\n".join(lines)


def build_check(report: dict[str, object]) -> dict[str, object]:
    overall = str(report.get("overall_exposure_bucket", "unknown"))
    proof_status = _get(report.get("proof_summary"), "proof_status")
    missing = cast("list[object]", report.get("missing_artifacts", []))
    conclusion = _check_conclusion(overall, proof_status, missing)
    check: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": report.get("label", "local_demo"),
        "conclusion": conclusion,
        "overall_exposure_bucket": overall,
        "proof_status": proof_status,
        "summary": report.get("executive_summary", ""),
        "action_items": list(cast("list[object]", report.get("next_actions", []))),
        "reason_codes": ["EXPOSURE_REPORT_READY"],
        "reason_code": "EXPOSURE_REPORT_READY",
    }
    check["artifact_hash"] = hash_obj(check)
    if find_forbidden_keys(check):
        check["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return check


def _check_conclusion(overall: str, proof_status: str, missing: list[object]) -> str:
    if missing or proof_status != "exposure_proof_valid":
        return "neutral"
    if overall == "critical":
        return "failure"
    if overall == "high":
        return "action_required"
    return "success"
