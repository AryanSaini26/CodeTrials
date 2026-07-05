"""Red-team evidence bundle (v2.4).

Hashes every red-team artifact — surface, catalog, suite, run, evaluation, score, remediation plan,
and policy pack — into a public-safe evidence manifest, and bundles/verifies it. Reuses the Gateway
hashing helpers. Public-safe: hashes and counts only.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import cast

from codetrials.redteam.common import find_forbidden_keys, hash_obj, make_id, sha

EVIDENCE_SLOTS: tuple[str, ...] = (
    "attack_surface",
    "attack_catalog",
    "redteam_suite",
    "run_results",
    "evaluation",
    "security_score",
    "remediation_plan",
    "policy_pack",
)

REQUIRED_SLOTS: tuple[str, ...] = ("redteam_suite", "run_results", "evaluation")


def _hash(value: object) -> str:
    if value is None:
        return hash_obj(None)
    if isinstance(value, str):
        return sha(value)
    return hash_obj(value)


def build_evidence(artifacts: dict[str, object]) -> dict[str, object]:
    """Build a public-safe evidence manifest from red-team artifacts (missing -> empty hash)."""
    hashes = {slot: _hash(artifacts.get(slot)) for slot in EVIDENCE_SLOTS}
    present = [slot for slot in EVIDENCE_SLOTS if artifacts.get(slot) is not None]
    return {
        "evidence_id": make_id("ctrtev", [sorted(hashes.items())]),
        "schema_version": "1.0",
        "slot_hashes": hashes,
        "present_slots": present,
        "missing_required": [s for s in REQUIRED_SLOTS if artifacts.get(s) is None],
    }


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [s for s in REQUIRED_SLOTS if artifacts.get(s) is None]


def bundle_evidence(evidence: dict[str, object], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("redteam-evidence.json", json.dumps(evidence, indent=2, sort_keys=True))
    return out_path


def verify_evidence_bundle(bundle_path: Path) -> dict[str, object]:
    """Verify a bundle: recompute the manifest id from its slot hashes."""
    if not bundle_path.is_file():
        return {"valid": False, "reason": "bundle_missing"}
    try:
        with zipfile.ZipFile(bundle_path, "r") as archive:
            raw = archive.read("redteam-evidence.json").decode("utf-8")
    except (KeyError, zipfile.BadZipFile):
        return {"valid": False, "reason": "bundle_unreadable"}
    evidence = cast("dict[str, object]", json.loads(raw))
    hashes = cast("dict[str, object]", evidence.get("slot_hashes", {}))
    recomputed = make_id("ctrtev", [sorted(hashes.items())])
    valid = recomputed == str(evidence.get("evidence_id"))
    return {"valid": valid, "reason": "" if valid else "evidence_id_mismatch"}


def evidence_is_safe(evidence: dict[str, object]) -> bool:
    return find_forbidden_keys(evidence) == []
