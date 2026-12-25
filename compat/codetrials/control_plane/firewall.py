"""AI Agent PR Firewall product layer.

This module ties together the existing PR classifier, PR gate, policy proof, and
Agent Change Verification standard into a single local-first workflow. Real
provider API calls remain outside this MVP; commands produce deterministic local
artifacts and dry-run installation plans by default.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from codetrials.control_plane.classifier import PRClassification, classify_pr
from codetrials.control_plane.enforcement import REQUIRED_CHECK_NAME
from codetrials.policy import build_pr_gate_policy_proof, write_policy_proof
from codetrials.pr import PRGateReport, analyze_pr, render_pr_comment
from codetrials.standard import build_agent_change_record

FirewallMode = Literal["warn", "enforce"]
FirewallVerdict = Literal["pass", "warn", "block"]


@dataclass(frozen=True, slots=True)
class FirewallCheckPayload:
    name: str
    conclusion: Literal["success", "neutral", "failure"]
    summary: str
    text: str


@dataclass(frozen=True, slots=True)
class FirewallEvaluation:
    repo: str
    pr: int
    mode: FirewallMode
    verdict: FirewallVerdict
    classification: PRClassification
    gate: PRGateReport
    required_check: str
    reasons: tuple[str, ...]
    artifact_directory: str
    acv_package_path: str
    policy_proof_path: str
    comment_path: str
    check_payload: FirewallCheckPayload


def evaluate_firewall_pr(
    *,
    repo: str,
    pr: int,
    diff_text: str = "",
    mode: FirewallMode = "warn",
    out_dir: Path,
    author: str | None = None,
    branch: str | None = None,
    title: str | None = None,
    body: str | None = None,
    has_valid_attestation: bool = False,
) -> FirewallEvaluation:
    """Evaluate a PR and write local firewall artifacts."""
    classification = classify_pr(
        author=author,
        branch=branch,
        title=title,
        body=body,
        has_valid_attestation=has_valid_attestation,
    )
    gate = analyze_pr(diff_text)
    verdict = _firewall_verdict(gate, classification)
    reasons = _reasons(gate, classification)

    artifact_dir = out_dir / _safe_repo(repo) / f"pr-{pr}"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    policy_proof = build_pr_gate_policy_proof(gate, policy_id=f"{repo}#{pr}")
    policy_proof_path = write_policy_proof(policy_proof, artifact_dir / "policy-proof.json")
    comment = render_firewall_comment(repo, pr, verdict, classification, gate, reasons)
    comment_path = artifact_dir / "pr-comment.md"
    comment_path.write_text(comment + "\n", encoding="utf-8")
    acv_record = build_agent_change_record(
        pr_url=f"https://github.com/{repo}/pull/{pr}",
        policy_proof_path=policy_proof_path,
    )
    acv_path = artifact_dir / "acv-package.json"
    acv_path.write_text(
        json.dumps(acv_record.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    check_payload = firewall_check_payload(verdict, mode, reasons)
    check_path = artifact_dir / "github-check.json"
    check_path.write_text(
        json.dumps(asdict(check_payload), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    result = FirewallEvaluation(
        repo=repo,
        pr=pr,
        mode=mode,
        verdict=verdict,
        classification=classification,
        gate=gate,
        required_check=REQUIRED_CHECK_NAME,
        reasons=reasons,
        artifact_directory=str(artifact_dir),
        acv_package_path=str(acv_path),
        policy_proof_path=str(policy_proof_path),
        comment_path=str(comment_path),
        check_payload=check_payload,
    )
    (artifact_dir / "firewall-result.json").write_text(
        firewall_result_json(result),
        encoding="utf-8",
    )
    return result


def firewall_result_json(result: FirewallEvaluation) -> str:
    """Return a public-safe JSON result payload."""
    payload = {
        "repo": result.repo,
        "pr": result.pr,
        "mode": result.mode,
        "verdict": result.verdict,
        "classification": {
            "classification": result.classification.classification,
            "agent_name": result.classification.agent_name,
            "confidence": result.classification.confidence,
            "evidence": list(result.classification.evidence),
        },
        "gate": {
            "verdict": result.gate.verdict,
            "changed_files": list(result.gate.changed_files),
            "reasons": list(result.gate.reasons),
            "finding_count": len(result.gate.findings),
            "injection_hit_count": len(result.gate.injection_hits),
        },
        "required_check": result.required_check,
        "reasons": list(result.reasons),
        "artifacts": {
            "directory": result.artifact_directory,
            "acv_package": result.acv_package_path,
            "policy_proof": result.policy_proof_path,
            "comment": result.comment_path,
        },
        "check_payload": asdict(result.check_payload),
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def firewall_check_payload(
    verdict: FirewallVerdict, mode: FirewallMode, reasons: tuple[str, ...]
) -> FirewallCheckPayload:
    """Build a GitHub-check-compatible payload without calling GitHub."""
    conclusion: Literal["success", "neutral", "failure"]
    if verdict == "block" and mode == "enforce":
        conclusion = "failure"
    elif verdict == "pass":
        conclusion = "success"
    else:
        conclusion = "neutral"
    summary = f"CodeTrials PR Firewall: {verdict}"
    text = "\n".join(f"- {reason}" for reason in reasons) if reasons else "No concerns detected."
    return FirewallCheckPayload(
        name=REQUIRED_CHECK_NAME,
        conclusion=conclusion,
        summary=summary,
        text=text,
    )


def render_firewall_comment(
    repo: str,
    pr: int,
    verdict: FirewallVerdict,
    classification: PRClassification,
    gate: PRGateReport,
    reasons: tuple[str, ...],
) -> str:
    """Render a concise PR comment for the firewall result."""
    lines = [
        f"## CodeTrials AI Agent PR Firewall: {verdict.upper()}",
        "",
        f"PR: `{repo}#{pr}`",
        (
            "Classification: "
            f"`{classification.classification}` "
            f"(confidence {classification.confidence:.2f})"
        ),
        f"Changed files: {len(gate.changed_files)}",
        "",
    ]
    if reasons:
        lines.append("Reasons:")
        lines.extend(f"- {reason}" for reason in reasons)
        lines.append("")
    lines.append("Gate detail:")
    lines.append(render_pr_comment(gate))
    return "\n".join(lines)


def uninstall_firewall_plan(repo: str) -> tuple[str, ...]:
    """Describe what uninstall would remove; no remote mutation is performed."""
    return (
        f"Remove required check {REQUIRED_CHECK_NAME!r} from {repo} branch protection.",
        "Remove .github/workflows/codetrials.yml if it is only used for the firewall.",
        "Keep historical .codetrials/firewall artifacts for auditability.",
    )


def _firewall_verdict(gate: PRGateReport, classification: PRClassification) -> FirewallVerdict:
    if gate.verdict == "block":
        return "block"
    if gate.verdict == "warn":
        return "warn"
    if classification.classification in {"agent", "hybrid"} and classification.confidence < 0.75:
        return "warn"
    return "pass"


def _reasons(gate: PRGateReport, classification: PRClassification) -> tuple[str, ...]:
    reasons = list(gate.reasons)
    reasons.append(
        f"PR classified as {classification.classification}"
        + (f" ({classification.agent_name})" if classification.agent_name else "")
    )
    reasons.extend(classification.evidence)
    if not gate.changed_files:
        reasons.append("no diff supplied; artifact-only dry-run evaluation")
    return tuple(reasons)


def _safe_repo(repo: str) -> str:
    return repo.replace("/", "__").replace(":", "_").replace("..", "_")
