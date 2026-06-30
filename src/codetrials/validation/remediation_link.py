"""Bridge from validated exploit paths to the Verified Remediation Factory.

Turns a validation run's validated findings into a remediation `Finding`, runs the full
remediation workflow, and makes the regression pack a required verification gate. The
remediation proof can then link the validation proof. Public-safe throughout.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.validation.store import load_record

_VALIDATION_TO_FINDING = {
    "idor": "auth",
    "broken_access_control": "auth",
    "sqli": "sqli",
    "command_injection": "command_injection",
    "xss": "xss",
    "path_traversal": "path_traversal",
    "ssrf": "ssrf",
    "dependency_reachability": "dependency",
}


def validated_finding(repo_root: Path, run_id: str = "latest") -> Finding | None:
    run = load_record(repo_root, "runs", run_id)
    if not isinstance(run, dict):
        return None
    results = cast("list[dict[str, object]]", cast("dict[str, object]", run).get("results", []))
    validated = [r for r in results if r.get("status") == "validated"]
    if not validated:
        return None
    first = validated[0]
    category = _VALIDATION_TO_FINDING.get(str(first.get("category", "")), "auth")
    run_key = str(cast("dict[str, object]", run).get("run_id", run_id))
    return finding_from_dict({
        "finding_id": f"ctfnd_val_{run_key[-8:]}",
        "source": "custom", "source_finding_id": str(first.get("scenario_id", "")),
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": run_key, "line_bucket": "unknown",
        "public_safe_summary": f"validated {first.get('category')} exploit path",
        "created_at": "t",
    })


def run_validation_remediation(repo_root: Path, run_id: str = "latest"):  # type: ignore[no-untyped-def]
    from codetrials.remediation.store import init_layout, save_finding_artifact, save_record
    from codetrials.remediation.workflows.engine import run_remediation
    from codetrials.remediation.workflows.patches import safe_patch_for

    finding = validated_finding(repo_root, run_id)
    if finding is None:
        return None
    init_layout(repo_root)
    save_record(repo_root, "findings", finding.finding_id, finding.to_dict())
    result = run_remediation(repo_root, finding, patch_diff=safe_patch_for(finding))
    save_record(repo_root, "verification", f"{finding.finding_id}-risk-delta",
                result.risk_delta.to_dict())
    save_finding_artifact(repo_root, finding.finding_id, "attempt-latest.json",
                          result.attempt.to_dict())
    return finding, result


def validation_proof_link(repo_root: Path, run_id: str = "latest") -> dict[str, object]:
    from codetrials.validation.proof import build_validation_proof

    try:
        proof = build_validation_proof(repo_root, run_id)
    except Exception:
        return {"validation_proof_hash": "", "decision": "unsupported"}
    import hashlib
    import json

    return {
        "validation_proof_id": proof.proof_id,
        "validation_proof_hash": hashlib.sha256(
            json.dumps(proof.to_dict(), sort_keys=True).encode()).hexdigest(),
        "decision": proof.decision,
    }
