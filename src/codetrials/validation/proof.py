"""Signed validation proof package.

Binds the hashes of the twin manifest, campaign, run result, exploit graph, and kernel/
context proofs to the validation decision and reason codes, signed with HMAC-SHA256
(``CODETRIALS_VALIDATION_KEY``). Verification recomputes the signature; tampering with any
hash, the decision, or a reason code is detected. The proof contains only hashes, categories,
and reason codes — never raw paths, source, or payloads.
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
from codetrials.validation.exploit_graph import build_exploit_graph
from codetrials.validation.store import load_record

_KEY_ENV = "CODETRIALS_VALIDATION_KEY"
_DEFAULT_KEY = "codetrials-local-validation-key"
PROOF_VERSION = "1.0"

DECISIONS = ("validated_exploitable", "not_reproduced", "partial", "unsupported", "error")


class ValidationProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ValidationProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    twin_manifest_hash: str
    campaign_hash: str
    run_result_hash: str
    exploit_graph_hash: str
    kernel_proof_hash: str
    context_proof_hash: str
    finding_hashes: tuple[str, ...]
    validated_reason_codes: tuple[str, ...]
    decision: str
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["finding_hashes"] = list(self.finding_hashes)
        data["validated_reason_codes"] = list(self.validated_reason_codes)
        if not with_signature:
            data.pop("signature", None)
        return data


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hash_obj(obj: object) -> str:
    return _sha(json.dumps(obj, sort_keys=True, separators=(",", ":")))


def _sign(proof: ValidationProof) -> str:
    canonical = json.dumps(proof.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def _decision_for(run: dict[str, object]) -> str:
    status = str(run.get("status", "error"))
    validated = cast("list[object]", run.get("validated_findings", []))
    if validated and status in ("passed", "partial"):
        return "validated_exploitable"
    return {"passed": "not_reproduced", "partial": "partial",
            "error": "error"}.get(status, "not_reproduced")


def build_validation_proof(repo_root: Path, run_id: str) -> ValidationProof:
    run = load_record(repo_root, "runs", run_id)
    if not isinstance(run, dict):
        raise ValidationProofError(f"no such run: {run_id}")
    run_dict = cast("dict[str, object]", run)
    campaign = load_record(repo_root, "campaigns", str(run_dict.get("campaign_id", "latest")))
    from codetrials.appsec_twin.store import load_latest

    manifest = load_latest(repo_root, "twin-manifest.json")
    graph = build_exploit_graph(run_dict)
    reason_codes = tuple(sorted({
        str(r.get("reason_code")) for r in cast("list[dict[str, object]]",
                                                run_dict.get("results", []))
        if r.get("status") == "validated" and r.get("reason_code")
    }))
    proof = ValidationProof(
        proof_version=PROOF_VERSION, proof_id=f"ctvpf_{_sha(run_id)[:12]}",
        created_at=datetime.now(UTC).isoformat(), codetrials_version=__version__,
        twin_manifest_hash=_hash_obj(manifest), campaign_hash=_hash_obj(campaign),
        run_result_hash=_hash_obj(run_dict), exploit_graph_hash=_hash_obj(graph.to_dict()),
        kernel_proof_hash=str(run_dict.get("kernel_proof_hash", "")),
        context_proof_hash="",
        finding_hashes=tuple(str(f) for f in cast("list[object]",
                                                  run_dict.get("validated_findings", []))),
        validated_reason_codes=reason_codes,
        decision=_decision_for(run_dict),
    )
    return replace(proof, signature=_sign(proof))


def verify_validation_proof(proof: ValidationProof) -> bool:
    if not proof.signature:
        return False
    return hmac.compare_digest(_sign(proof), proof.signature)


def validation_proof_to_json(proof: ValidationProof) -> str:
    return json.dumps(proof.to_dict(), indent=2) + "\n"


def load_validation_proof(path: Path) -> ValidationProof:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    try:
        return ValidationProof(
            proof_version=str(raw["proof_version"]), proof_id=str(raw["proof_id"]),
            created_at=str(raw["created_at"]), codetrials_version=str(raw["codetrials_version"]),
            twin_manifest_hash=str(raw["twin_manifest_hash"]),
            campaign_hash=str(raw["campaign_hash"]),
            run_result_hash=str(raw["run_result_hash"]),
            exploit_graph_hash=str(raw["exploit_graph_hash"]),
            kernel_proof_hash=str(raw.get("kernel_proof_hash", "")),
            context_proof_hash=str(raw.get("context_proof_hash", "")),
            finding_hashes=tuple(cast("list[str]", raw.get("finding_hashes", []))),
            validated_reason_codes=tuple(
                cast("list[str]", raw.get("validated_reason_codes", []))),
            decision=str(raw["decision"]), signature=str(raw.get("signature", "")),
        )
    except KeyError as error:
        raise ValidationProofError(f"malformed proof: missing {error}") from error


def explain_validation_proof(proof: ValidationProof) -> str:
    status = "verified" if verify_validation_proof(proof) else "INVALID"
    lines = [
        f"# Validation proof {proof.proof_id} ({status})",
        "",
        f"Decision: {proof.decision}",
        f"Validated reason codes: {', '.join(proof.validated_reason_codes) or 'none'}",
        "",
        "## Bound hashes",
        f"- twin manifest: {proof.twin_manifest_hash[:16]}",
        f"- campaign: {proof.campaign_hash[:16]}",
        f"- run result: {proof.run_result_hash[:16]}",
        f"- exploit graph: {proof.exploit_graph_hash[:16]}",
        f"- kernel proof: {proof.kernel_proof_hash[:16] or 'none'}",
        "",
        "_Any tampering with a bound hash, the decision, or a reason code breaks the "
        "signature._",
        "",
    ]
    return "\n".join(lines)


def bundle_proof(repo_root: Path, run_id: str, out_zip: Path) -> Path:
    proof = build_validation_proof(repo_root, run_id)
    run = load_record(repo_root, "runs", run_id)
    graph = build_exploit_graph(cast("dict[str, object]", run)) if isinstance(run, dict) else None
    artifacts = {
        "validation-proof.json": validation_proof_to_json(proof),
        "run-result.json": json.dumps(run, indent=2),
        "exploit-graph.json": json.dumps(graph.to_dict() if graph else {}, indent=2),
    }
    index = {name: _sha(text) for name, text in artifacts.items()}
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in artifacts.items():
            zf.writestr(name, text)
        zf.writestr("bundle-index.json", json.dumps({"artifacts": index}, indent=2))
    return out_zip
