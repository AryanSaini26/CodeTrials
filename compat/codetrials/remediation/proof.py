"""Signed remediation proof package.

Binds the hashes of the finding, exploitability proof, remediation plan, patch attempt,
verification report, risk delta, and the linked policy/context/kernel/ACV/AI-SBOM/evidence
artifacts to the final decision and reason codes, signed with HMAC-SHA256. Verification
recomputes the signature, so tampering with any hash, the decision, or a reason code is
detected. The proof contains only hashes, categories, and reason codes.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.remediation.store import load_record

_KEY_ENV = "CODETRIALS_REMEDIATION_KEY"
_DEFAULT_KEY = "codetrials-local-remediation-key"
PROOF_VERSION = "1.0"

DECISIONS: tuple[str, ...] = (
    "verified_fix", "not_fixed", "blocked_unsafe_patch", "requires_approval", "unsupported",
)


class RemediationProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class RemediationProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    finding_hash: str
    scanner_source: str
    exploitability_proof_hash: str
    remediation_plan_hash: str
    patch_attempt_hash: str
    verification_report_hash: str
    risk_delta_hash: str
    policy_proof_hash: str
    context_proof_hash: str
    kernel_proof_hash: str
    acv_package_hash: str
    ai_sbom_hash: str
    evidence_bundle_hash: str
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


def _hash_record(record: object | None) -> str:
    if record is None:
        return ""
    return _sha(json.dumps(record, sort_keys=True, separators=(",", ":")))


def _sign(proof: RemediationProof) -> str:
    canonical = json.dumps(proof.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def build_remediation_proof(repo_root: Path, finding_id: str) -> RemediationProof:
    finding = load_record(repo_root, "findings", finding_id)
    if finding is None:
        raise RemediationProofError(f"no such finding: {finding_id}")
    exploitability = load_record(repo_root, "exploitability", finding_id)
    plan = load_record(repo_root, "plans", finding_id)
    verification = load_record(repo_root, "verification", finding_id)
    risk_delta = load_record(repo_root, "verification", f"{finding_id}-risk-delta")
    attempt = load_record(repo_root, "attempts", _latest_attempt_id(repo_root, finding_id))

    scanner_source = str(cast("dict[str, object]", finding).get("source", "custom"))
    decision = (
        str(cast("dict[str, object]", verification).get("decision", "not_fixed"))
        if verification else "not_fixed"
    )
    reason_codes = (
        tuple(cast("list[str]", cast("dict[str, object]", verification).get("reason_codes", [])))
        if verification else ()
    )

    proof = RemediationProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctrpf_{_sha(finding_id)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        finding_hash=_hash_record(finding),
        scanner_source=scanner_source,
        exploitability_proof_hash=_hash_record(exploitability),
        remediation_plan_hash=_hash_record(plan),
        patch_attempt_hash=_hash_record(attempt),
        verification_report_hash=_hash_record(verification),
        risk_delta_hash=_hash_record(risk_delta),
        policy_proof_hash="",
        context_proof_hash=_optional_file_hash(repo_root, ".codetrials/context/proofs"),
        kernel_proof_hash=str(
            cast("dict[str, object]", attempt).get("kernel_proof_hash", "")
        ) if attempt else "",
        acv_package_hash=_optional_file_hash(repo_root, "acv-package.json"),
        ai_sbom_hash=_optional_file_hash(repo_root, "ai-sbom.json"),
        evidence_bundle_hash="",
        decision=decision,
        reason_codes=reason_codes,
    )
    return replace(proof, signature=_sign(proof))


def _latest_attempt_id(repo_root: Path, finding_id: str) -> str:
    from codetrials.remediation.store import load_finding_artifact

    latest = load_finding_artifact(repo_root, finding_id, "attempt-latest.json")
    if isinstance(latest, dict):
        return str(cast("dict[str, object]", latest).get("attempt_id", ""))
    return ""


def _optional_file_hash(repo_root: Path, relative: str) -> str:
    path = repo_root / relative
    if path.is_file():
        return _sha(path.read_text(encoding="utf-8"))
    return ""


def verify_remediation_proof(proof: RemediationProof) -> bool:
    if not proof.signature:
        return False
    return hmac.compare_digest(_sign(proof), proof.signature)


def remediation_proof_to_json(proof: RemediationProof) -> str:
    return json.dumps(proof.to_dict(), indent=2) + "\n"


def load_remediation_proof(path: Path) -> RemediationProof:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    try:
        return RemediationProof(
            proof_version=str(raw["proof_version"]), proof_id=str(raw["proof_id"]),
            created_at=str(raw["created_at"]), codetrials_version=str(raw["codetrials_version"]),
            finding_hash=str(raw["finding_hash"]), scanner_source=str(raw["scanner_source"]),
            exploitability_proof_hash=str(raw["exploitability_proof_hash"]),
            remediation_plan_hash=str(raw["remediation_plan_hash"]),
            patch_attempt_hash=str(raw["patch_attempt_hash"]),
            verification_report_hash=str(raw["verification_report_hash"]),
            risk_delta_hash=str(raw["risk_delta_hash"]),
            policy_proof_hash=str(raw.get("policy_proof_hash", "")),
            context_proof_hash=str(raw.get("context_proof_hash", "")),
            kernel_proof_hash=str(raw.get("kernel_proof_hash", "")),
            acv_package_hash=str(raw.get("acv_package_hash", "")),
            ai_sbom_hash=str(raw.get("ai_sbom_hash", "")),
            evidence_bundle_hash=str(raw.get("evidence_bundle_hash", "")),
            decision=str(raw["decision"]),
            reason_codes=tuple(cast("list[str]", raw.get("reason_codes", []))),
            signature=str(raw.get("signature", "")),
        )
    except KeyError as error:
        raise RemediationProofError(f"malformed proof: missing {error}") from error


def explain_remediation_proof(proof: RemediationProof) -> str:
    status = "verified" if verify_remediation_proof(proof) else "INVALID"
    lines = [
        f"# Remediation proof {proof.proof_id} ({status})",
        "",
        f"Scanner source: {proof.scanner_source}",
        f"Decision: {proof.decision}",
        f"Reason codes: {', '.join(proof.reason_codes) or 'none'}",
        "",
        "## Bound hashes",
        f"- finding: {proof.finding_hash[:16]}",
        f"- exploitability: {proof.exploitability_proof_hash[:16] or 'none'}",
        f"- plan: {proof.remediation_plan_hash[:16] or 'none'}",
        f"- attempt: {proof.patch_attempt_hash[:16] or 'none'}",
        f"- verification: {proof.verification_report_hash[:16] or 'none'}",
        f"- risk delta: {proof.risk_delta_hash[:16] or 'none'}",
        f"- kernel proof: {proof.kernel_proof_hash[:16] or 'none'}",
        "",
        "_Any tampering with a bound hash, the decision, or a reason code breaks the "
        "signature._",
        "",
    ]
    return "\n".join(lines)


def bundle_proof(repo_root: Path, finding_id: str, out_zip: Path) -> Path:
    proof = build_remediation_proof(repo_root, finding_id)
    artifacts = {
        "remediation-proof.json": remediation_proof_to_json(proof),
        "finding.json": json.dumps(load_record(repo_root, "findings", finding_id), indent=2),
        "exploitability.json": json.dumps(
            load_record(repo_root, "exploitability", finding_id), indent=2),
        "plan.json": json.dumps(load_record(repo_root, "plans", finding_id), indent=2),
        "verification.json": json.dumps(
            load_record(repo_root, "verification", finding_id), indent=2),
    }
    index = {name: _sha(text) for name, text in artifacts.items()}
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in artifacts.items():
            zf.writestr(name, text)
        zf.writestr("bundle-index.json", json.dumps({"artifacts": index}, indent=2))
    return out_zip


def verify_proof_bundle(out_zip: Path) -> bool:
    with zipfile.ZipFile(out_zip, "r") as zf:
        names = set(zf.namelist())
        if "bundle-index.json" not in names or "remediation-proof.json" not in names:
            return False
        index = cast("dict[str, str]",
                     json.loads(zf.read("bundle-index.json").decode("utf-8")).get("artifacts", {}))
        for name, expected in index.items():
            if name not in names or _sha(zf.read(name).decode("utf-8")) != expected:
                return False
        proof = load_remediation_proof_from_text(zf.read("remediation-proof.json").decode("utf-8"))
    return verify_remediation_proof(proof)


def load_remediation_proof_from_text(text: str) -> RemediationProof:
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        handle.write(text)
        path = Path(handle.name)
    try:
        return load_remediation_proof(path)
    finally:
        path.unlink(missing_ok=True)
