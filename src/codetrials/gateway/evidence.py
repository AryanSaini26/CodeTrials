"""Gateway evidence bundle (Phase 20).

Creates an evidence manifest linking hashes of every gateway decision artifact, a portable evidence
bundle (zip), and a verifier. Tampering with a bound artifact fails verification; missing required
artifacts fail. Public-safe: hashes and categories only.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.gateway.common import hash_obj, make_id

# Artifact slots bound into the evidence manifest (name -> whether required).
EVIDENCE_SLOTS: tuple[tuple[str, bool], ...] = (
    ("agent", True),
    ("tool", True),
    ("server", False),
    ("attestation", False),
    ("permission_verification", False),
    ("policy", True),
    ("context", False),
    ("credential_plan", False),
    ("credential_lease", False),
    ("call_decision", True),
    ("dlp_labels", False),
    ("dataflow", False),
    ("approval", False),
    ("quarantine", False),
    ("kill_event", False),
    ("session_trace", False),
    ("incident_feedback", False),
)


@dataclass(frozen=True, slots=True)
class GatewayEvidence:
    evidence_id: str
    schema_version: str
    artifact_hashes: dict[str, str]
    missing_required: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "evidence_id": self.evidence_id,
            "schema_version": self.schema_version,
            "artifact_hashes": self.artifact_hashes,
            "missing_required": list(self.missing_required),
        }


def build_evidence(artifacts: dict[str, object | None]) -> GatewayEvidence:
    hashes: dict[str, str] = {}
    missing: list[str] = []
    for name, required in EVIDENCE_SLOTS:
        value = artifacts.get(name)
        if value is None:
            if required:
                missing.append(name)
            continue
        hashes[name] = hash_obj(value)
    return GatewayEvidence(
        evidence_id=make_id("ctgwev", [sorted(hashes)]),
        schema_version="1.0",
        artifact_hashes=hashes,
        missing_required=tuple(missing),
    )


def bundle_evidence(
    evidence: GatewayEvidence, artifacts: dict[str, object | None], out_path: Path
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("gateway-evidence.json", json.dumps(evidence.to_dict(), indent=2))
        for name, value in artifacts.items():
            if value is not None:
                archive.writestr(f"artifacts/{name}.json", json.dumps(value, indent=2))
    return out_path


def verify_evidence_bundle(bundle_path: Path) -> dict[str, object]:
    if not bundle_path.is_file():
        return {"verified": False, "error": "bundle not found"}
    with zipfile.ZipFile(bundle_path, "r") as archive:
        try:
            manifest = cast("dict[str, object]",
                            json.loads(archive.read("gateway-evidence.json")))
        except KeyError:
            return {"verified": False, "error": "manifest missing"}
        recorded = cast("dict[str, object]", manifest.get("artifact_hashes", {}))
        mismatches: list[str] = []
        for name, recorded_hash in recorded.items():
            member = f"artifacts/{name}.json"
            try:
                payload = json.loads(archive.read(member))
            except KeyError:
                mismatches.append(name)
                continue
            if hash_obj(payload) != str(recorded_hash):
                mismatches.append(name)
    missing = cast("list[object]", manifest.get("missing_required", []))
    verified = not mismatches and not missing
    return {"verified": verified, "mismatches": mismatches,
            "missing_required": [str(m) for m in missing]}


def evidence_from_dict(raw: dict[str, object]) -> GatewayEvidence:
    hashes_raw = raw.get("artifact_hashes", {})
    hashes = {str(k): str(v) for k, v in cast("dict[str, object]", hashes_raw).items()} \
        if isinstance(hashes_raw, dict) else {}
    return GatewayEvidence(
        evidence_id=str(raw.get("evidence_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        artifact_hashes=hashes,
        missing_required=tuple(str(x) for x in cast("list[object]",
                                                    raw.get("missing_required", []))),
    )


def explain_evidence(evidence: GatewayEvidence) -> str:
    return (
        f"Evidence {evidence.evidence_id}: {len(evidence.artifact_hashes)} artifacts bound; "
        f"missing required {', '.join(evidence.missing_required) or 'none'}."
    )
