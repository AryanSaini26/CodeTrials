"""Source-free exposure feed adapters for existing CodeTrials systems (Phase 14).

Projects the agentic exposure result into compact, source-free feeds that existing systems (Gateway,
MCP Trust, Identity, Change, Live, Trust, ADR, AgentOps, WorkGraph) can consume as additional
evidence. These are read-only projections — they never grant, revoke, block, or remediate anything,
and they never rebuild the target systems. Hashes, buckets, categories, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj
from codetrials.exposure.reasons import FEED_TARGETS

SCHEMA_VERSION = "1.0"

FEED_FILENAMES: dict[str, str] = {
    "gateway": "gateway-exposure-feed.json",
    "mcp-trust": "mcp-trust-exposure-feed.json",
    "identity": "identity-exposure-feed.json",
    "change": "change-exposure-feed.json",
    "live": "live-exposure-feed.json",
    "trust": "trust-exposure-feed.json",
    "adr": "adr-exposure-feed.json",
    "agentops": "agentops-exposure-feed.json",
    "workgraph": "workgraph-exposure-feed.json",
}


def _get(artifact: object, key: str, default: str = "unknown") -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value is not None:
            return str(value)
    return default


def build_feed(
    target: str,
    *,
    graph: dict[str, object] | None = None,
    paths: dict[str, object] | None = None,
    blast_radius: dict[str, object] | None = None,
    chokepoints: dict[str, object] | None = None,
    remediation: dict[str, object] | None = None,
    scorecard: dict[str, object] | None = None,
    proof: dict[str, object] | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free exposure feed projection for a target system."""
    target = target if target in FEED_TARGETS else "gateway"
    missing = [
        name for name, value in (("graph", graph), ("scorecard", scorecard))
        if not isinstance(value, dict)]

    feed: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "feed_target": target,
        "label": label,
        "exposure_graph_hash": _get(graph, "exposure_graph_hash"),
        "overall_exposure_bucket": _get(scorecard, "overall_exposure_bucket", "unknown"),
        "top_exposure_path_bucket": _get(paths, "worst_path_risk_bucket", "unknown"),
        "blast_radius_bucket": _get(blast_radius, "blast_radius_bucket", "unknown"),
        "choke_point_category": _get(chokepoints, "top_choke_point_category", "none"),
        "remediation_category": _first_remediation(remediation),
        "proof_status_bucket": _get(proof, "proof_status", "exposure_proof_invalid"),
        "evidence_freshness_bucket": "missing" if missing else "fresh",
        "artifact_hashes": {
            "scorecard": _get(scorecard, "artifact_hash"),
            "exposure_proof": _get(proof, "artifact_hash"),
        },
        "limitations": [
            "exposure_feed_is_source_free_evidence_only",
            "exposure_feed_does_not_grant_revoke_block_or_remediate",
        ],
        "reason_codes": (
            ["EXPOSURE_FEED_READY"] if not missing
            else ["EXPOSURE_FEED_READY", "EXPOSURE_GRAPH_SOURCE_MISSING"]),
        "reason_code": "EXPOSURE_FEED_READY",
    }
    feed["artifact_hash"] = hash_obj(feed)
    if find_forbidden_keys(feed):
        feed["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return feed


def _first_remediation(remediation: dict[str, object] | None) -> str:
    if isinstance(remediation, dict):
        actions = remediation.get("actions")
        if isinstance(actions, list) and actions and isinstance(actions[0], dict):
            return str(cast("dict[str, object]", actions[0]).get("remediation_category", "none"))
    return "none"


def feed_filename(target: str) -> str:
    return FEED_FILENAMES.get(target, "gateway-exposure-feed.json")


def validate_feed(feed: object) -> dict[str, object]:
    if not isinstance(feed, dict):
        return {"valid": False, "forbidden": [], "reason_code": "EXPOSURE_FEED_READY"}
    data = cast("dict[str, object]", feed)
    forbidden = find_forbidden_keys(data)
    structural = str(data.get("feed_target", "")) in FEED_TARGETS
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "EXPOSURE_PRIVACY_VIOLATION" if forbidden else "EXPOSURE_FEED_READY"),
    }


def explain_feed(feed: object) -> str:
    if not isinstance(feed, dict):
        return "Exposure feed: unknown."
    data = cast("dict[str, object]", feed)
    return (
        f"Exposure feed -> {data.get('feed_target', 'unknown')}: overall "
        f"{data.get('overall_exposure_bucket', 'unknown')}, blast radius "
        f"{data.get('blast_radius_bucket', 'unknown')}. "
        "Source-free evidence only — never grants, revokes, blocks, or remediates."
    )
