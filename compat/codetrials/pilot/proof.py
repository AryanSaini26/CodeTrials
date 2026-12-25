"""Independently verifiable proof artifacts for the Production Pilot Runtime."""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from codetrials.pilot.runtime_store import pilot_latest, public_safe

PROOF_ARTIFACTS: tuple[str, ...] = (
    "pilot_config",
    "deployment_bundle_manifest",
    "github_app_manifest",
    "webhook_state",
    "mcp_sensor_config",
    "ci_events",
    "telemetry_schema",
    "privacy_policy",
    "normalized_telemetry",
    "event_store",
    "refresh_result",
    "pilot_report",
    "security_review_package",
)

_LATEST_FILES: dict[str, str] = {
    "pilot_config": "pilot-config.yaml",
    "deployment_bundle_manifest": "integration-state.json",
    "github_app_manifest": "github-app-manifest.json",
    "webhook_state": "webhook-state.json",
    "mcp_sensor_config": "mcp-sensor-config.json",
    "ci_events": "ci-events.json",
    "telemetry_schema": "telemetry-schema.json",
    "privacy_policy": "privacy-policy.yaml",
    "normalized_telemetry": "normalized-telemetry.json",
    "refresh_result": "refresh-result.json",
    "pilot_report": "pilot-report.html",
}

ArtifactKind = Literal["file", "directory"]


@dataclass(frozen=True, slots=True)
class ProofArtifact:
    key: str
    kind: ArtifactKind
    path: Path
    relative_path: str
    sha256: str
    size_bytes: int

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "kind": self.kind,
            "path": self.relative_path,
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
        }


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hash_file(path: Path) -> tuple[str, int]:
    data = path.read_bytes()
    return _sha256_bytes(data), len(data)


def _hash_directory(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    for child in sorted(item for item in path.rglob("*") if item.is_file()):
        if child.is_symlink():
            raise ValueError(f"refusing to hash symlink in proof package: {child}")
        relative = child.relative_to(path).as_posix()
        data = child.read_bytes()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(data)
        total += len(data)
    return digest.hexdigest(), total


def _relative(repo_root: Path, path: Path) -> str:
    resolved = path.resolve()
    root = repo_root.resolve()
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError as error:
        raise ValueError(f"proof artifact is outside repository: {path}") from error


def _artifact_path(repo_root: Path, key: str) -> tuple[ArtifactKind, Path | None]:
    latest = pilot_latest(repo_root)
    if key == "event_store":
        for candidate in (latest / "pilot-events.jsonl", repo_root / "pilot-events.jsonl"):
            if candidate.is_file():
                return "file", candidate
        return "file", None
    if key == "security_review_package":
        path = repo_root / "pilot-security-review-package"
        return "directory", path if path.is_dir() else None
    path = latest / _LATEST_FILES[key]
    return "file", path if path.is_file() else None


def collect_proof_artifacts(repo_root: Path) -> tuple[ProofArtifact, ...]:
    """Collect and hash all required proof artifacts."""
    artifacts: list[ProofArtifact] = []
    missing: list[str] = []
    for key in PROOF_ARTIFACTS:
        kind, path = _artifact_path(repo_root, key)
        if path is None:
            missing.append(key)
            continue
        sha256, size = _hash_directory(path) if kind == "directory" else _hash_file(path)
        artifacts.append(
            ProofArtifact(
                key=key,
                kind=kind,
                path=path,
                relative_path=_relative(repo_root, path),
                sha256=sha256,
                size_bytes=size,
            )
        )
    if missing:
        raise ValueError(f"missing required proof artifact(s): {', '.join(missing)}")
    return tuple(artifacts)


def _proof_payload(artifacts: tuple[ProofArtifact, ...]) -> dict[str, object]:
    artifact_rows = [artifact.to_dict() for artifact in artifacts]
    payload: dict[str, object] = {
        "schema_version": "2.7",
        "kind": "pilot_proof",
        "created_at": _now(),
        "artifact_count": len(artifacts),
        "artifact_hashes": artifact_rows,
        "public_safe_summary": (
            f"pilot proof covers {len(artifacts)} source-free artifact(s) by SHA-256"),
    }
    payload["proof_hash"] = _sha256_bytes(
        json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    )
    return payload


def build_pilot_proof(repo_root: Path, out: Path) -> dict[str, object]:
    """Build and write the latest pilot proof."""
    artifacts = collect_proof_artifacts(repo_root)
    payload = _proof_payload(artifacts)
    if not public_safe(payload):  # pragma: no cover - defensive
        raise ValueError("pilot proof contains forbidden private fields")
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    out.write_text(text, encoding="utf-8")
    latest_proof = pilot_latest(repo_root) / "pilot-proof.json"
    if latest_proof.resolve() != out.resolve():
        latest_proof.write_text(text, encoding="utf-8")
    return payload


def _load_proof(path: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("pilot proof must be a JSON object")
    return cast(dict[str, object], payload_obj)


def verify_pilot_proof(repo_root: Path, path: Path) -> dict[str, object]:
    """Verify a pilot proof against current local artifacts."""
    proof = _load_proof(path)
    errors: list[str] = []
    if proof.get("schema_version") != "2.7":
        errors.append("schema_version must be 2.7")
    artifact_rows = proof.get("artifact_hashes")
    if not isinstance(artifact_rows, list):
        errors.append("artifact_hashes must be a list")
        artifact_rows = []
    seen: set[str] = set()
    for row_obj in cast(list[object], artifact_rows):
        if not isinstance(row_obj, dict):
            errors.append("artifact row must be an object")
            continue
        row = cast(dict[str, object], row_obj)
        key = str(row.get("key", ""))
        rel = str(row.get("path", ""))
        expected = str(row.get("sha256", ""))
        kind = str(row.get("kind", "file"))
        seen.add(key)
        target = repo_root / rel
        if not target.exists():
            errors.append(f"{key}: artifact missing")
            continue
        try:
            actual, _size = (
                _hash_directory(target) if kind == "directory" else _hash_file(target)
            )
        except (OSError, ValueError) as error:
            errors.append(f"{key}: {error}")
            continue
        if actual != expected:
            errors.append(f"{key}: sha256 mismatch")
    missing_rows = [key for key in PROOF_ARTIFACTS if key not in seen]
    errors.extend(f"{key}: proof row missing" for key in missing_rows)
    safe = public_safe(proof)
    if not safe:
        errors.append("proof contains forbidden private fields")
    return {
        "schema_version": "2.7",
        "valid": not errors,
        "artifact_count": len(seen),
        "errors": errors,
        "public_safe": safe,
    }


def explain_pilot_proof(repo_root: Path, path: Path) -> str:
    result = verify_pilot_proof(repo_root, path)
    lines = [
        "# Production Pilot Runtime proof",
        "",
        f"Valid: {result['valid']}",
        f"Artifacts: {result['artifact_count']}/{len(PROOF_ARTIFACTS)}",
        "",
    ]
    errors = cast(list[str], result["errors"])
    if errors:
        lines.append("Verification issues:")
        lines.extend(f"- {error}" for error in errors)
    else:
        lines.append("All required pilot proof hashes verify.")
    return "\n".join(lines) + "\n"


def write_pilot_proof_bundle(repo_root: Path, out: Path) -> Path:
    """Write a zip bundle containing the proof plus hashed artifacts."""
    proof_path = pilot_latest(repo_root) / "pilot-proof.json"
    build_pilot_proof(repo_root, proof_path)
    proof = _load_proof(proof_path)
    rows = cast(list[object], proof["artifact_hashes"])
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(proof_path, "pilot-proof.json")
        for row_obj in rows:
            row = cast(dict[str, object], row_obj)
            rel = str(row["path"])
            target = repo_root / rel
            if target.is_dir():
                for child in sorted(item for item in target.rglob("*") if item.is_file()):
                    if child.is_symlink():
                        raise ValueError(f"refusing to bundle symlink: {child}")
                    archive.write(child, child.relative_to(repo_root).as_posix())
            else:
                archive.write(target, rel)
    return out
