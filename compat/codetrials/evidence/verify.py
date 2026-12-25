"""Build, verify, and export evidence bundles for a suite run."""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.db import RunRepository
from codetrials.evidence.manifest import EvidenceManifest, build_manifest, manifest_to_dict
from codetrials.evidence.provenance import build_provenance


@dataclass(frozen=True, slots=True)
class EvidenceBundle:
    directory: Path
    manifest: EvidenceManifest
    artifact_count: int


@dataclass(frozen=True, slots=True)
class EvidenceVerification:
    ok: bool
    checked: int
    mismatches: tuple[str, ...]
    missing: tuple[str, ...]

    @property
    def reason(self) -> str:
        if self.ok:
            return f"all {self.checked} artifact(s) match the manifest"
        problems: list[str] = []
        if self.missing:
            problems.append(f"{len(self.missing)} missing")
        if self.mismatches:
            problems.append(f"{len(self.mismatches)} modified")
        return ", ".join(problems) or "verification failed"


def build_evidence(
    history: RunRepository, repo_root: Path, suite_run_id: str
) -> EvidenceBundle:
    """Write the evidence bundle for a suite run and return its location."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    evidence_dir = Path(suite.artifact_directory) / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    manifest = build_manifest(history, repo_root, suite_run_id)
    manifest_bytes = _json_bytes(manifest_to_dict(manifest))
    (evidence_dir / "manifest.json").write_bytes(manifest_bytes)
    (evidence_dir / "manifest.sha256").write_text(
        _sha256_bytes(manifest_bytes) + "  manifest.json\n", encoding="utf-8"
    )
    (evidence_dir / "artifacts.sha256").write_text(
        _artifacts_listing(manifest), encoding="utf-8"
    )
    (evidence_dir / "provenance.json").write_bytes(
        _json_bytes(asdict(build_provenance(repo_root)))
    )
    _copy_if_exists(Path(suite.artifact_directory) / "suite-report.json", evidence_dir)
    _copy_if_exists(Path(suite.artifact_directory) / "suite-report.html", evidence_dir)

    artifact_count = sum(len(run.artifacts) for run in manifest.runs)
    return EvidenceBundle(
        directory=evidence_dir, manifest=manifest, artifact_count=artifact_count
    )


def verify_evidence(repo_root: Path, suite_run_id: str) -> EvidenceVerification:
    """Recompute artifact hashes and compare them to the stored manifest."""
    manifest_path = (
        repo_root / ".codetrials" / "runs" / suite_run_id / "evidence" / "manifest.json"
    )
    if not manifest_path.is_file():
        raise ValueError(
            f"no evidence bundle for {suite_run_id}; run 'codetrials evidence build' first"
        )
    raw = cast(object, json.loads(manifest_path.read_text(encoding="utf-8")))
    payload = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    mismatches: list[str] = []
    missing: list[str] = []
    checked = 0
    runs = payload.get("runs", [])
    if not isinstance(runs, list):
        runs = []
    for run in cast("list[object]", runs):
        if not isinstance(run, dict):
            continue
        for entry in cast("list[object]", cast("dict[str, object]", run).get("artifacts", [])):
            if not isinstance(entry, dict):
                continue
            artifact = cast("dict[str, object]", entry)
            relative = str(artifact.get("path", ""))
            expected = str(artifact.get("sha256", ""))
            checked += 1
            path = repo_root / relative
            if not path.is_file():
                missing.append(relative)
                continue
            if _sha256_file(path) != expected:
                mismatches.append(relative)
    return EvidenceVerification(
        ok=not mismatches and not missing,
        checked=checked,
        mismatches=tuple(mismatches),
        missing=tuple(missing),
    )


def export_evidence(
    history: RunRepository, repo_root: Path, suite_run_id: str, destination: Path
) -> Path:
    """Build the bundle if needed and zip it to ``destination``."""
    bundle = build_evidence(history, repo_root, suite_run_id)
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(bundle.directory.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(bundle.directory).as_posix())
    return destination


def _artifacts_listing(manifest: EvidenceManifest) -> str:
    lines = [
        f"{artifact.sha256}  {artifact.path}"
        for run in manifest.runs
        for artifact in run.artifacts
    ]
    return "\n".join(lines) + ("\n" if lines else "")


def _copy_if_exists(source: Path, evidence_dir: Path) -> None:
    if source.is_file():
        (evidence_dir / source.name).write_bytes(source.read_bytes())


def _json_bytes(payload: object) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()
