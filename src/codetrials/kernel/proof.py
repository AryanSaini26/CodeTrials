"""Signed kernel proof: an independently verifiable record of containment decisions.

A kernel proof binds the hashes of the policy, intent, backend attestation, execution
manifest, and each broker report to the final decision and its reason codes, signed with
HMAC-SHA256. Verification recomputes the signature, so tampering with any hash, the
decision, a reason code, or the backend attestation is detected. The proof links to the
Context Firewall proof, the ACV package, and the AI-SBOM when present, and contains only
hashes, categories, and reason codes — never raw context, paths, or secrets.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.kernel.egress_broker import build_egress_report
from codetrials.kernel.fs_broker import build_filesystem_report
from codetrials.kernel.manifest import build_manifest, manifest_hash
from codetrials.kernel.process_broker import build_process_report
from codetrials.kernel.resources import build_resource_report
from codetrials.kernel.secret_broker import build_secret_report
from codetrials.kernel.store import artifact_dir, load_cell

_KEY_ENV = "CODETRIALS_KERNEL_KEY"
_DEFAULT_KEY = "codetrials-local-kernel-key"
PROOF_VERSION = "1.0"


class KernelProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class KernelProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    cell_id: str
    backend: str
    backend_attestation_hash: str
    policy_hash: str
    intent_hash: str
    context_proof_hash: str
    execution_manifest_hash: str
    filesystem_report_hash: str
    egress_report_hash: str
    process_report_hash: str
    secret_report_hash: str
    resource_report_hash: str
    acv_package_hash: str
    ai_sbom_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        if not with_signature:
            data.pop("signature", None)
        return data


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hash_obj(obj: object) -> str:
    return _sha(json.dumps(obj, sort_keys=True, separators=(",", ":")))


def _sign(proof: KernelProof) -> str:
    canonical = json.dumps(proof.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def _backend_attestation_hash(repo_root: Path, cell_id: str, backend: str) -> str:
    from codetrials.kernel.store import load_artifact

    container = load_artifact(repo_root, cell_id, "container-config.json")
    if isinstance(container, dict):
        return _hash_obj(cast("dict[str, object]", container))
    sim = load_artifact(repo_root, cell_id, "simulation.json")
    if isinstance(sim, dict):
        return _hash_obj(cast("dict[str, object]", sim))
    return _sha(backend)


def _optional_hash(path: Path) -> str:
    if path.is_file():
        return _sha(path.read_text(encoding="utf-8"))
    return ""


def _context_proof_hash(repo_root: Path, cell_id: str) -> str:
    cell = load_cell(repo_root, cell_id)
    if cell is None:
        return ""
    proofs_dir = repo_root / ".codetrials" / "context" / "proofs"
    candidate = proofs_dir / f"{cell.runtime_session_id}.json"
    return _optional_hash(candidate)


def build_kernel_proof(repo_root: Path, cell_id: str) -> KernelProof:
    cell = load_cell(repo_root, cell_id)
    if cell is None:
        raise KernelProofError(f"no such cell: {cell_id}")
    from codetrials.kernel.policy import compile_policy, load_policy

    policy_path = artifact_dir(repo_root, cell_id) / "policy.yaml"
    policy = load_policy(policy_path) if policy_path.is_file() else compile_policy(repo_root)

    manifest = build_manifest(repo_root, cell_id)
    fs_report = build_filesystem_report(repo_root, cell_id)
    egress_report = build_egress_report(repo_root, cell_id)
    process_report = build_process_report(repo_root, cell_id)
    secret_report = build_secret_report(repo_root, cell_id)
    resource_report = build_resource_report(repo_root, cell_id, policy)

    proof = KernelProof(
        proof_version=PROOF_VERSION,
        proof_id=f"kproof_{cell_id}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        cell_id=cell_id,
        backend=cell.backend,
        backend_attestation_hash=_backend_attestation_hash(repo_root, cell_id, cell.backend),
        policy_hash=cell.policy_hash,
        intent_hash=cell.intent_hash,
        context_proof_hash=_context_proof_hash(repo_root, cell_id),
        execution_manifest_hash=manifest_hash(manifest),
        filesystem_report_hash=_hash_obj(fs_report.to_public_dict()),
        egress_report_hash=_hash_obj(egress_report.to_public_dict()),
        process_report_hash=_hash_obj(process_report.to_public_dict()),
        secret_report_hash=_hash_obj(secret_report.to_public_dict()),
        resource_report_hash=_hash_obj(resource_report.to_dict()),
        acv_package_hash=_optional_hash(repo_root / "acv-package.json"),
        ai_sbom_hash=_optional_hash(repo_root / "ai-sbom.json"),
        decision=manifest.decision,
        reason_codes=manifest.reason_codes,
    )
    return replace(proof, signature=_sign(proof))


def verify_kernel_proof(proof: KernelProof) -> bool:
    if not proof.signature:
        return False
    return hmac.compare_digest(_sign(proof), proof.signature)


def kernel_proof_to_json(proof: KernelProof) -> str:
    return json.dumps(proof.to_dict(), indent=2) + "\n"


def save_kernel_proof(repo_root: Path, proof: KernelProof, out: Path | None = None) -> Path:
    default = artifact_dir(repo_root, proof.cell_id) / "kernel-proof.json"
    target = out if out is not None else default
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(kernel_proof_to_json(proof), encoding="utf-8")
    return target


def load_kernel_proof(path: Path) -> KernelProof:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    try:
        return KernelProof(
            proof_version=str(raw["proof_version"]), proof_id=str(raw["proof_id"]),
            created_at=str(raw["created_at"]), codetrials_version=str(raw["codetrials_version"]),
            cell_id=str(raw["cell_id"]), backend=str(raw["backend"]),
            backend_attestation_hash=str(raw["backend_attestation_hash"]),
            policy_hash=str(raw["policy_hash"]), intent_hash=str(raw["intent_hash"]),
            context_proof_hash=str(raw.get("context_proof_hash", "")),
            execution_manifest_hash=str(raw["execution_manifest_hash"]),
            filesystem_report_hash=str(raw["filesystem_report_hash"]),
            egress_report_hash=str(raw["egress_report_hash"]),
            process_report_hash=str(raw["process_report_hash"]),
            secret_report_hash=str(raw["secret_report_hash"]),
            resource_report_hash=str(raw["resource_report_hash"]),
            acv_package_hash=str(raw.get("acv_package_hash", "")),
            ai_sbom_hash=str(raw.get("ai_sbom_hash", "")),
            decision=str(raw["decision"]),
            reason_codes=tuple(cast("list[str]", raw.get("reason_codes", []))),
            signature=str(raw.get("signature", "")),
        )
    except KeyError as error:
        raise KernelProofError(f"malformed proof: missing {error}") from error


def explain_kernel_proof(proof: KernelProof) -> str:
    status = "verified" if verify_kernel_proof(proof) else "INVALID"
    lines = [
        f"# Kernel proof {proof.proof_id} ({status})",
        "",
        f"Cell: {proof.cell_id}",
        f"Backend: {proof.backend}",
        f"Decision: {proof.decision}",
        f"Reason codes: {', '.join(proof.reason_codes) or 'none'}",
        "",
        "## Bound hashes",
        f"- policy: {proof.policy_hash[:16]}",
        f"- intent: {proof.intent_hash[:16]}",
        f"- backend attestation: {proof.backend_attestation_hash[:16]}",
        f"- execution manifest: {proof.execution_manifest_hash[:16]}",
        f"- filesystem report: {proof.filesystem_report_hash[:16]}",
        f"- egress report: {proof.egress_report_hash[:16]}",
        f"- process report: {proof.process_report_hash[:16]}",
        f"- secret report: {proof.secret_report_hash[:16]}",
        f"- resource report: {proof.resource_report_hash[:16]}",
        "",
        "## Links",
        f"- context proof: {proof.context_proof_hash[:16] or 'none'}",
        f"- ACV package: {proof.acv_package_hash[:16] or 'none'}",
        f"- AI-SBOM: {proof.ai_sbom_hash[:16] or 'none'}",
        "",
        "_Any tampering with a bound hash, the decision, or the backend attestation breaks "
        "the signature._",
        "",
    ]
    return "\n".join(lines)
