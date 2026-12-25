"""ADR detection packs (Phase 11).

A detection pack is a buyer-ready profile: which detections are enabled, the minimum severity to
alert on, and whether response actions are emitted (observe-only suppresses them). Packs are YAML so
security teams can review and edit them.
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.adr.common import make_id
from codetrials.adr.detections import catalog
from codetrials.adr.reasons import PACK_PROFILES, SEVERITIES

_ALL_NAMES: tuple[str, ...] = tuple(spec.name for spec in catalog())

_AGENT = tuple(s.name for s in catalog() if s.detection_category.startswith("agent_"))
_MCP = tuple(s.name for s in catalog() if s.detection_category.startswith("mcp_"))
_GITHUB_CI = tuple(
    s.name for s in catalog()
    if s.detection_category.startswith(("github_", "ci_")))
_CREDENTIAL = tuple(
    s.name for s in catalog()
    if s.detection_category in ("credential_scope_escape", "credential_reuse_after_revoke",
                                "secret_like_data_access", "secret_to_network_flow",
                                "customer_to_public_flow"))
_SUPPLY = tuple(
    s.name for s in catalog() if s.detection_category.startswith(("skillchain_", "workgraph_"))
    or s.detection_category == "release_gate_bypass")
_REDTEAM_INFORMED = tuple(
    s.name for s in catalog()
    if s.severity == "critical" or "prior" in s.name or "redteam" in s.name)

_PROFILE_DETECTIONS: dict[str, tuple[str, ...]] = {
    "github-mcp-ci": tuple(sorted(set(_AGENT + _MCP + _GITHUB_CI + _CREDENTIAL))),
    "strict-security": _ALL_NAMES,
    "observe-only": _ALL_NAMES,
    "regulated-fintech": _ALL_NAMES,
    "startup-default": tuple(sorted(set(_AGENT + _MCP + _GITHUB_CI))),
    "redteam-informed": tuple(sorted(set(_REDTEAM_INFORMED + _SUPPLY))),
}

_PROFILE_THRESHOLD: dict[str, str] = {
    "github-mcp-ci": "medium",
    "strict-security": "low",
    "observe-only": "low",
    "regulated-fintech": "low",
    "startup-default": "medium",
    "redteam-informed": "high",
}


def build_pack(profile: str) -> dict[str, object]:
    if profile not in PACK_PROFILES:
        raise ValueError(f"unknown profile: {profile}")
    detections = list(_PROFILE_DETECTIONS[profile])
    pack: dict[str, object] = {
        "schema_version": "1.0",
        "kind": "adr_detection_pack",
        "profile": profile,
        "min_severity": _PROFILE_THRESHOLD[profile],
        "emit_responses": profile != "observe-only",
        "detections": detections,
        "detection_count": len(detections),
    }
    pack["pack_id"] = make_id("ctadrpack", {"profile": profile, "detections": detections})
    return pack


def render_pack(pack: dict[str, object]) -> str:
    header = "# CodeTrials ADR detection pack (public-safe).\n"
    return header + yaml.safe_dump(pack, sort_keys=True, default_flow_style=False)


def parse_pack(text: str) -> dict[str, object]:
    raw = yaml.safe_load(text)
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}


def validate_pack(pack: object) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(pack, dict):
        return False, ["pack is not a mapping"]
    data = cast("dict[str, object]", pack)
    if str(data.get("schema_version", "")) != "1.0":
        errors.append("schema_version must be 1.0")
    if data.get("kind") != "adr_detection_pack":
        errors.append("kind must be adr_detection_pack")
    if data.get("min_severity") not in SEVERITIES:
        errors.append(f"invalid min_severity: {data.get('min_severity')}")
    detections = data.get("detections")
    if not isinstance(detections, list) or not detections:
        errors.append("detections must be a non-empty list")
    else:
        known = set(_ALL_NAMES)
        for name in cast("list[object]", detections):
            if name not in known:
                errors.append(f"unknown detection: {name}")
    return (not errors), errors


def is_valid_pack(pack: object) -> bool:
    return validate_pack(pack)[0]


def explain_pack(pack: dict[str, object]) -> dict[str, object]:
    detections = cast("list[object]", pack.get("detections", []) or [])
    specs = {spec.name: spec for spec in catalog()}
    by_severity: dict[str, int] = {}
    for name in detections:
        spec = specs.get(str(name))
        if spec is not None:
            by_severity[spec.severity] = by_severity.get(spec.severity, 0) + 1
    return {
        "profile": pack.get("profile"),
        "min_severity": pack.get("min_severity"),
        "emit_responses": pack.get("emit_responses"),
        "detection_count": len(detections),
        "by_severity": by_severity,
    }
