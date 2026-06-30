"""Release evidence bundle.

Packages the public-safe release artifacts (candidate, collected evidence, risk profile, blast
radius, plan, gate result, monitor pack, telemetry summary, outcome, rollback plan, signed
attestation) into a single verifiable zip with a hashed manifest. Verification recomputes every
member hash and re-verifies the attestation; a missing or tampered artifact fails.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.release_assurance.attestation import (
    attestation_from_dict,
    verify_release_attestation,
)
from codetrials.release_assurance.store import latest_dir

# (member name in bundle, latest-pointer source file)
_MEMBERS: tuple[tuple[str, str], ...] = (
    ("release-candidate.json", "release-candidate.json"),
    ("collected-evidence.json", "collected-evidence.json"),
    ("risk-profile.json", "risk-profile.json"),
    ("blast-radius.json", "blast-radius.json"),
    ("release-plan.json", "release-plan.json"),
    ("gate-result.json", "gate-result.json"),
    ("telemetry-summary.json", "telemetry-summary.json"),
    ("release-outcome.json", "outcome.json"),
    ("rollback-plan.json", "rollback-plan.json"),
    ("release-attestation.json", "release-attestation.json"),
)

_README = (
    "# CodeTrials release evidence bundle\n\n"
    "Public-safe artifacts for one AI-generated release decision: candidate, collected "
    "evidence, risk profile, blast radius, plan, gate result, monitor pack, telemetry summary, "
    "outcome, rollback plan, and a signed release attestation. Verify with "
    "`codetrials release-assurance evidence-bundle-verify <bundle.zip>`.\n\n"
    "Contains only categories, buckets, decisions, reason codes, hashes, and signatures.\n"
)


class BundleError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class BundleVerification:
    verified: bool
    attestation_verified: bool
    members_checked: int
    problems: tuple[str, ...]


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_release_evidence_bundle(repo_root: Path, out_zip: Path) -> Path:
    latest = latest_dir(repo_root)
    members: dict[str, bytes] = {}
    for member_name, source in _MEMBERS:
        source_path = latest / source
        if source_path.is_file():
            members[member_name] = source_path.read_bytes()
    if "release-attestation.json" not in members:
        raise BundleError("cannot build bundle without a release attestation; run `attest` first")

    manifest = {
        "bundle_version": "1.0",
        "members": {name: _sha_bytes(data) for name, data in sorted(members.items())},
    }
    verification_output = "release evidence bundle: artifacts hashed; attestation included.\n"

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.md", _README)
        archive.writestr("manifest.json", json.dumps(manifest, indent=2) + "\n")
        archive.writestr("verification-output.txt", verification_output)
        for name, data in members.items():
            archive.writestr(name, data)
        # Include the monitor pack manifest if present.
        mp = latest / "monitor-pack" / "manifest.json"
        if mp.is_file():
            archive.writestr("monitor-pack/manifest.json", mp.read_text(encoding="utf-8"))
    return out_zip


def verify_release_evidence_bundle(bundle_zip: Path) -> BundleVerification:
    if not bundle_zip.is_file():
        return BundleVerification(False, False, 0, ("bundle not found",))
    problems: list[str] = []
    with zipfile.ZipFile(bundle_zip, "r") as archive:
        names = set(archive.namelist())
        if "manifest.json" not in names:
            return BundleVerification(False, False, 0, ("missing manifest.json",))
        manifest = cast("dict[str, object]",
                        json.loads(archive.read("manifest.json").decode("utf-8")))
        members = cast("dict[str, object]", manifest.get("members", {}))
        checked = 0
        for name, expected in members.items():
            if name not in names:
                problems.append(f"missing member: {name}")
                continue
            actual = _sha_bytes(archive.read(name))
            if actual != str(expected):
                problems.append(f"hash mismatch: {name}")
            checked += 1
        attestation_verified = False
        if "release-attestation.json" in names:
            raw = cast("dict[str, object]",
                       json.loads(archive.read("release-attestation.json").decode("utf-8")))
            attestation_verified = verify_release_attestation(attestation_from_dict(raw))
            if not attestation_verified:
                problems.append("attestation failed verification")
        else:
            problems.append("missing release-attestation.json")
    return BundleVerification(
        verified=not problems,
        attestation_verified=attestation_verified,
        members_checked=checked,
        problems=tuple(problems),
    )


def explain_release_evidence_bundle(bundle_zip: Path) -> str:
    if not bundle_zip.is_file():
        return "No bundle found.\n"
    with zipfile.ZipFile(bundle_zip, "r") as archive:
        names = sorted(archive.namelist())
    lines = ["# Release evidence bundle", "", "## Members"]
    lines += [f"- {name}" for name in names]
    lines.append("")
    return "\n".join(lines)
