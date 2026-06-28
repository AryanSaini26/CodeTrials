"""Fold kernel evidence into bundles, ACV packages, and AI-SBOMs.

Builds a self-contained, tamper-evident kernel evidence bundle (manifest, proof, and the
filesystem/egress/process/secret/resource reports, plus a hash index), and produces the
kernel references that the ACV package and AI-SBOM embed. Verification recomputes the index
hashes, so tampering with any kernel artifact fails the bundle. All bundle contents are
public-safe.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path

from codetrials.kernel.egress_broker import build_egress_report
from codetrials.kernel.fs_broker import build_filesystem_report
from codetrials.kernel.manifest import build_manifest, manifest_hash
from codetrials.kernel.process_broker import build_process_report
from codetrials.kernel.proof import build_kernel_proof, verify_kernel_proof
from codetrials.kernel.resources import build_resource_report
from codetrials.kernel.secret_broker import build_secret_report
from codetrials.kernel.store import load_cell


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _policy(repo_root: Path, cell_id: str):  # type: ignore[no-untyped-def]
    from codetrials.kernel.policy import compile_policy, load_policy
    from codetrials.kernel.store import artifact_dir

    policy_path = artifact_dir(repo_root, cell_id) / "policy.yaml"
    return load_policy(policy_path) if policy_path.is_file() else compile_policy(repo_root)


def collect_kernel_artifacts(repo_root: Path, cell_id: str) -> dict[str, str]:
    """Return a mapping of artifact filename -> JSON text for the cell."""
    policy = _policy(repo_root, cell_id)
    manifest = build_manifest(repo_root, cell_id)
    proof = build_kernel_proof(repo_root, cell_id)
    artifacts = {
        "kernel-manifest.json": json.dumps(manifest.to_dict(), indent=2),
        "kernel-proof.json": json.dumps(proof.to_dict(), indent=2),
        "filesystem-report.json": json.dumps(
            build_filesystem_report(repo_root, cell_id).to_public_dict(), indent=2),
        "egress-report.json": json.dumps(
            build_egress_report(repo_root, cell_id).to_public_dict(), indent=2),
        "process-report.json": json.dumps(
            build_process_report(repo_root, cell_id).to_public_dict(), indent=2),
        "secret-report.json": json.dumps(
            build_secret_report(repo_root, cell_id).to_public_dict(), indent=2),
        "resource-report.json": json.dumps(
            build_resource_report(repo_root, cell_id, policy).to_dict(), indent=2),
    }
    return artifacts


def build_kernel_evidence_bundle(repo_root: Path, cell_id: str, out_zip: Path) -> Path:
    artifacts = collect_kernel_artifacts(repo_root, cell_id)
    index = {name: _sha(text) for name, text in artifacts.items()}
    bundle_manifest = {
        "bundle_version": "1.0",
        "cell_id": cell_id,
        "artifacts": index,
        "index_hash": _sha(json.dumps(index, sort_keys=True)),
    }
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in artifacts.items():
            zf.writestr(name, text + "\n")
        zf.writestr("kernel-bundle-manifest.json", json.dumps(bundle_manifest, indent=2) + "\n")
    return out_zip


@dataclass(frozen=True, slots=True)
class BundleVerification:
    ok: bool
    reason: str
    mismatches: tuple[str, ...]


def verify_kernel_evidence_bundle(out_zip: Path) -> BundleVerification:
    with zipfile.ZipFile(out_zip, "r") as zf:
        names = set(zf.namelist())
        if "kernel-bundle-manifest.json" not in names:
            return BundleVerification(False, "missing bundle manifest", ())
        manifest = json.loads(zf.read("kernel-bundle-manifest.json").decode("utf-8"))
        index: dict[str, str] = manifest.get("artifacts", {})
        mismatches: list[str] = []
        for name, expected in index.items():
            if name not in names:
                mismatches.append(name)
                continue
            actual = _sha(zf.read(name).decode("utf-8").rstrip("\n"))
            if actual != expected:
                mismatches.append(name)
        if mismatches:
            return BundleVerification(False, "artifact hash mismatch", tuple(mismatches))
        # Also verify the embedded kernel proof signature.
        import tempfile

        from codetrials.kernel.proof import load_kernel_proof

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write(zf.read("kernel-proof.json").decode("utf-8"))
            proof_path = Path(handle.name)
        proof_ok = verify_kernel_proof(load_kernel_proof(proof_path))
        proof_path.unlink(missing_ok=True)
        if not proof_ok:
            return BundleVerification(False, "kernel proof signature invalid", ())
    return BundleVerification(True, "all kernel artifacts intact", ())


def kernel_acv_reference(repo_root: Path, cell_id: str) -> dict[str, object]:
    """A reference block linking an ACV package to the kernel proof."""
    proof = build_kernel_proof(repo_root, cell_id)
    manifest = build_manifest(repo_root, cell_id)
    return {
        "kernel": {
            "cell_id": cell_id,
            "backend": proof.backend,
            "kernel_proof_id": proof.proof_id,
            "kernel_proof_hash": _sha(json.dumps(proof.to_dict(), sort_keys=True)),
            "execution_manifest_hash": manifest_hash(manifest),
            "decision": proof.decision,
        }
    }


def kernel_ai_sbom_summary(repo_root: Path, cell_id: str) -> dict[str, object]:
    """An execution-containment summary for inclusion in an AI-SBOM."""
    cell = load_cell(repo_root, cell_id)
    manifest = build_manifest(repo_root, cell_id)
    fs = build_filesystem_report(repo_root, cell_id)
    egress = build_egress_report(repo_root, cell_id)
    secrets = build_secret_report(repo_root, cell_id)
    return {
        "execution_containment": {
            "cell_id": cell_id,
            "backend": cell.backend if cell else "unknown",
            "hard_isolation": cell.hard_isolation if cell else False,
            "decision": manifest.decision,
            "commands_run": manifest.command_count,
            "filesystem_blocked": fs.blocked,
            "network_blocked": egress.blocked,
            "secret_access_blocked": secrets.blocked,
            "reason_codes": list(manifest.reason_codes),
        }
    }
