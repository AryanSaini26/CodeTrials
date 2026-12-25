"""ADR evidence bundle (Phase 27).

Hashes every ADR artifact — telemetry manifest, sessions, detection pack/results, correlation graph,
incidents, risk score, timeline, response plan/result, SOC exports, feedback — plus linked
Gateway/Enterprise/Red Team/Skillchain/WorkGraph proof hashes into a public-safe manifest, and
bundles/verifies it. Public-safe: hashes and counts only.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import cast

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id, sha

EVIDENCE_SLOTS: tuple[str, ...] = (
    "telemetry_manifest",
    "telemetry_sources",
    "agent_sessions",
    "detection_pack",
    "detection_results",
    "correlation_graph",
    "incidents",
    "risk_score",
    "investigation_timeline",
    "response_plan",
    "response_result",
    "soc_exports",
    "incident_feedback",
    "linked_gateway_proof",
    "linked_enterprise_proof",
    "linked_redteam_proof",
    "linked_skillchain_proof",
    "linked_workgraph_proof",
)

REQUIRED_SLOTS: tuple[str, ...] = (
    "telemetry_manifest", "agent_sessions", "detection_results")


def _hash(value: object) -> str:
    if value is None:
        return hash_obj(None)
    if isinstance(value, str):
        return sha(value)
    return hash_obj(value)


def build_evidence(artifacts: dict[str, object]) -> dict[str, object]:
    """Build a public-safe ADR evidence manifest (missing slots -> empty hash)."""
    hashes = {slot: _hash(artifacts.get(slot)) for slot in EVIDENCE_SLOTS}
    present = [slot for slot in EVIDENCE_SLOTS if artifacts.get(slot) is not None]
    evidence: dict[str, object] = {
        "evidence_id": make_id("ctadrev", [sorted(hashes.items())]),
        "schema_version": "1.0",
        "kind": "adr_evidence",
        "slot_hashes": hashes,
        "present_slots": present,
        "missing_required": [s for s in REQUIRED_SLOTS if artifacts.get(s) is None],
    }
    return evidence


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [s for s in REQUIRED_SLOTS if artifacts.get(s) is None]


def bundle_evidence(evidence: dict[str, object], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("adr-evidence.json", json.dumps(evidence, indent=2, sort_keys=True))
    return out_path


def verify_evidence_bundle(bundle_path: Path) -> dict[str, object]:
    """Verify a bundle: recompute the manifest id from its slot hashes."""
    if not bundle_path.is_file():
        return {"valid": False, "reason": "bundle_missing"}
    try:
        with zipfile.ZipFile(bundle_path, "r") as archive:
            raw = archive.read("adr-evidence.json").decode("utf-8")
    except (KeyError, zipfile.BadZipFile):
        return {"valid": False, "reason": "bundle_unreadable"}
    evidence = cast("dict[str, object]", json.loads(raw))
    hashes = cast("dict[str, object]", evidence.get("slot_hashes", {}))
    recomputed = make_id("ctadrev", [sorted(hashes.items())])
    valid = recomputed == str(evidence.get("evidence_id"))
    return {"valid": valid, "reason": "" if valid else "evidence_id_mismatch"}


def evidence_is_safe(evidence: dict[str, object]) -> bool:
    return find_forbidden_keys(evidence) == []
