"""Incident evidence bundle packaging and verification."""

from __future__ import annotations

import hashlib
import json
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.proof import (
    IncidentProof,
    load_incident_proof_file,
    verify_incident_proof,
)

INCIDENT_EVIDENCE_BUNDLE_VERSION = "1.0"

_MEMBERS: tuple[tuple[str, str], ...] = (
    ("incident.json", "incident.json"),
    ("linked-release.json", "linked-release.json"),
    ("timeline.json", "timeline.json"),
    ("causal-graph.json", "causal-graph.json"),
    ("attribution.json", "attribution.json"),
    ("failure-classification.json", "failure-classification.json"),
    ("impact.json", "impact.json"),
    ("recovery-plan.json", "recovery-plan.json"),
    ("recovery-verification.json", "recovery-verification.json"),
    ("postmortem.md", "postmortem.md"),
    ("followups.json", "followups.json"),
    ("policy-update-plan.json", "policy-update-plan.json"),
    ("incident-proof.json", "incident-proof.json"),
)

_PROOF_MEMBER_HASH_FIELDS: tuple[tuple[str, str], ...] = (
    ("incident_hash", "incident.json"),
    ("linked_release_hash", "linked-release.json"),
    ("timeline_hash", "timeline.json"),
    ("causal_graph_hash", "causal-graph.json"),
    ("attribution_hash", "attribution.json"),
    ("failure_classification_hash", "failure-classification.json"),
    ("impact_hash", "impact.json"),
    ("recovery_plan_hash", "recovery-plan.json"),
    ("recovery_verification_hash", "recovery-verification.json"),
    ("postmortem_hash", "postmortem.md"),
    ("followups_hash", "followups.json"),
    ("policy_update_plan_hash", "policy-update-plan.json"),
)

_README = (
    "# CodeTrials incident evidence bundle\n\n"
    "Public-safe artifacts for one AI Change Incident Forensics record. The bundle "
    "contains the incident signal, release linkage, timeline, causal graph, "
    "attribution, failure classification, impact, recovery plan and verification, "
    "postmortem, follow-ups, policy update plan, and signed incident proof.\n\n"
    "Verify with `codetrials incident evidence verify <bundle.zip>`.\n\n"
    "Contains only categories, buckets, decisions, reason codes, hashes, and "
    "signatures. Unredacted operational logs, prompts, source code, customer "
    "identifiers, provider payloads, and secrets are intentionally excluded.\n"
)


class IncidentEvidenceBundleError(ValueError):
    """Raised when an incident evidence bundle cannot be built or verified."""


@dataclass(frozen=True, slots=True)
class IncidentEvidenceBundleVerification:
    verified: bool
    proof_verified: bool
    members_checked: int
    problems: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "verified": self.verified,
            "proof_verified": self.proof_verified,
            "members_checked": self.members_checked,
            "problems": list(self.problems),
        }


def build_incident_evidence_bundle(repo_root: Path, incident_id: str, out_zip: Path) -> Path:
    """Build a complete public-safe incident evidence bundle."""
    from codetrials.incident.proof import build_incident_proof
    from codetrials.incident.store import incident_latest_dir, save_incident_proof

    latest = incident_latest_dir(repo_root)
    if incident_id != "latest":
        raise IncidentEvidenceBundleError(
            "incident evidence bundles currently use latest artifacts"
        )
    proof = build_incident_proof(repo_root, incident_id)
    save_incident_proof(repo_root, proof)

    members: dict[str, bytes] = {}
    missing: list[str] = []
    for member_name, source_name in _MEMBERS:
        source = latest / source_name
        if not source.is_file():
            missing.append(source_name)
            continue
        members[member_name] = source.read_bytes()
    if missing:
        raise IncidentEvidenceBundleError(
            "cannot build incident evidence bundle; missing artifacts: "
            + ", ".join(sorted(missing))
        )

    evidence_links = _evidence_links(members)
    manifest = {
        "bundle_version": INCIDENT_EVIDENCE_BUNDLE_VERSION,
        "members": {name: _sha_bytes(data) for name, data in sorted(members.items())},
        "evidence_links": evidence_links,
    }
    verification_output = (
        "incident evidence bundle: artifacts hashed; incident proof included; "
        "public-safe evidence links captured.\n"
    )

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.md", _README)
        archive.writestr("manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        archive.writestr("evidence-links.json", json.dumps(evidence_links, indent=2) + "\n")
        archive.writestr("verification-output.txt", verification_output)
        for name, data in members.items():
            archive.writestr(name, data)
    return out_zip


def verify_incident_evidence_bundle(bundle_zip: Path) -> IncidentEvidenceBundleVerification:
    if not bundle_zip.is_file():
        return IncidentEvidenceBundleVerification(False, False, 0, ("bundle not found",))
    problems: list[str] = []
    checked = 0
    proof_verified = False
    try:
        with zipfile.ZipFile(bundle_zip, "r") as archive:
            names = set(archive.namelist())
            if "manifest.json" not in names:
                return IncidentEvidenceBundleVerification(
                    False,
                    False,
                    0,
                    ("missing manifest.json",),
                )
            manifest = _json_member(archive, "manifest.json")
            manifest_members = cast(Mapping[str, object], manifest.get("members", {}))
            for member_name, _ in _MEMBERS:
                if member_name not in manifest_members:
                    problems.append(f"manifest missing member: {member_name}")
            for name, expected in manifest_members.items():
                if name not in names:
                    problems.append(f"missing member: {name}")
                    continue
                actual = _sha_bytes(archive.read(name))
                if actual != str(expected):
                    problems.append(f"hash mismatch: {name}")
                checked += 1
            for required in ("README.md", "evidence-links.json", "verification-output.txt"):
                if required not in names:
                    problems.append(f"missing member: {required}")
            if "incident-proof.json" in names:
                proof = _proof_from_member(archive, "incident-proof.json")
                proof_result = verify_incident_proof(proof)
                proof_verified = proof_result.valid
                problems.extend(proof_result.errors)
                problems.extend(_proof_member_hash_problems(proof, archive, names))
            else:
                problems.append("missing incident-proof.json")
    except (
        OSError,
        zipfile.BadZipFile,
        json.JSONDecodeError,
        IncidentEvidenceBundleError,
    ) as error:
        return IncidentEvidenceBundleVerification(False, False, checked, (str(error),))
    return IncidentEvidenceBundleVerification(
        verified=not problems,
        proof_verified=proof_verified,
        members_checked=checked,
        problems=tuple(problems),
    )


def explain_incident_evidence_bundle(bundle_zip: Path) -> str:
    verification = verify_incident_evidence_bundle(bundle_zip)
    if not bundle_zip.is_file():
        return "No incident evidence bundle found.\n"
    with zipfile.ZipFile(bundle_zip, "r") as archive:
        names = sorted(archive.namelist())
    lines = [
        "# Incident evidence bundle",
        "",
        f"Status: {'verified' if verification.verified else 'INVALID'}",
        f"Proof: {'verified' if verification.proof_verified else 'invalid or missing'}",
        f"Members checked: {verification.members_checked}",
        "",
        "## Members",
    ]
    lines.extend(f"- {name}" for name in names)
    if verification.problems:
        lines.extend(["", "## Verification problems"])
        lines.extend(f"- {problem}" for problem in verification.problems)
    lines.append("")
    return "\n".join(lines)


def _proof_from_member(archive: zipfile.ZipFile, name: str) -> IncidentProof:
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / name
        path.write_bytes(archive.read(name))
        return load_incident_proof_file(path)


def _proof_member_hash_problems(
    proof: IncidentProof,
    archive: zipfile.ZipFile,
    names: set[str],
) -> list[str]:
    problems: list[str] = []
    for field, member_name in _PROOF_MEMBER_HASH_FIELDS:
        expected = str(getattr(proof, field))
        if not expected:
            problems.append(f"proof missing hash: {member_name}")
            continue
        if member_name not in names:
            problems.append(f"proof-bound member missing: {member_name}")
            continue
        actual = f"sha256:{_sha_bytes(archive.read(member_name))}"
        if actual != expected:
            problems.append(f"proof hash mismatch: {member_name}")
    return problems


def _evidence_links(members: Mapping[str, bytes]) -> dict[str, object]:
    links: dict[str, object] = {
        "linked_release_id": None,
        "release_evidence": [],
        "remediation_evidence": [],
        "validation_evidence": [],
    }
    linkage = _json_bytes(members.get("linked-release.json"))
    if linkage is not None:
        linked_release_id = linkage.get("linked_release_id")
        if isinstance(linked_release_id, str):
            links["linked_release_id"] = linked_release_id
        candidates = linkage.get("candidates", [])
        if isinstance(candidates, list):
            links["release_evidence"] = [
                _release_evidence_link(cast(Mapping[str, object], item))
                for item in cast(list[object], candidates)
                if isinstance(item, dict)
            ]
    recovery = _json_bytes(members.get("recovery-verification.json"))
    if recovery is not None:
        hashes = recovery.get("evidence_hashes", {})
        if isinstance(hashes, dict):
            links["remediation_evidence"] = [
                {"kind": str(key), "hash": str(value)}
                for key, value in sorted(cast(dict[object, object], hashes).items())
                if str(key) in {"recovery_plan", "release_linkage", "failure_classification"}
            ]
            links["validation_evidence"] = [
                {"kind": str(key), "hash": str(value)}
                for key, value in sorted(cast(dict[object, object], hashes).items())
                if str(key) in {"incident_signal", "impact"}
            ]
    return links


def _release_evidence_link(item: Mapping[str, object]) -> dict[str, object]:
    evidence_signals = item.get("evidence_signals", [])
    return {
        "release_id": str(item.get("release_id", "")),
        "decision": str(item.get("decision", "")),
        "evidence_signals": [str(value) for value in cast(list[object], evidence_signals)]
        if isinstance(evidence_signals, list)
        else [],
    }


def _json_member(archive: zipfile.ZipFile, name: str) -> Mapping[str, object]:
    data = json.loads(archive.read(name).decode("utf-8"))
    if not isinstance(data, dict):
        raise IncidentEvidenceBundleError(f"{name} must contain a JSON object")
    return cast(Mapping[str, object], data)


def _json_bytes(data: bytes | None) -> Mapping[str, object] | None:
    if data is None:
        return None
    try:
        raw = json.loads(data.decode("utf-8"))
    except json.JSONDecodeError:
        return None
    if isinstance(raw, dict):
        return cast(Mapping[str, object], raw)
    return None


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
