"""Tamper-evident policy proof artifacts.

Policy proofs are intentionally small, public-safe records. They bind a policy
snapshot to the redacted inputs considered by the gate, list the matched rules,
and include a deterministic local signature so auditors can detect accidental or
malicious edits without needing the full CodeTrials database.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from codetrials.policy.decisions import PolicyReport, RunDecision
from codetrials.policy.schema import PolicyConfig
from codetrials.pr.gate import PRGateReport

POLICY_PROOF_VERSION = "1.0"
DECISION_ENGINE_VERSION = "codetrials.policy.v1"
_SIGNING_CONTEXT = "codetrials-policy-proof-v1"

PolicyProofDecision = Literal["allow", "warn", "block", "require_approval"]


class PolicyProofError(ValueError):
    """Raised when a policy proof cannot be loaded or verified."""


class PolicyProofRule(BaseModel):
    """A policy rule that contributed to a proof decision."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str
    expression_hash: str
    reason_code: str
    decision: PolicyProofDecision

    @field_validator("expression_hash")
    @classmethod
    def expression_hash_is_sha256(cls, value: str) -> str:
        _validate_sha256(value, "expression_hash")
        return value


class PolicyProof(BaseModel):
    """Auditable explanation of a policy decision."""

    model_config = ConfigDict(extra="forbid")

    policy_proof_version: str = POLICY_PROOF_VERSION
    proof_id: str = Field(default_factory=lambda: f"policy-proof-{uuid.uuid4().hex}")
    created_at: str = Field(default_factory=lambda: _utc_now())
    source_type: Literal["suite_run", "pr_gate", "runtime_session"]
    source_ref: str
    policy_hash: str
    input_hash: str
    decision: PolicyProofDecision
    matched_rules: list[PolicyProofRule] = Field(default_factory=lambda: list[PolicyProofRule]())
    unmatched_required_rules: list[str] = Field(default_factory=lambda: list[str]())
    evaluation_time_ms: int
    decision_engine_version: str = DECISION_ENGINE_VERSION
    policy_snapshot: dict[str, Any]
    input_summary: dict[str, Any]
    signature: str

    @field_validator("policy_proof_version")
    @classmethod
    def version_is_supported(cls, value: str) -> str:
        if value != POLICY_PROOF_VERSION:
            raise ValueError(f"unsupported policy proof version: {value}")
        return value

    @field_validator("policy_hash", "input_hash", "signature")
    @classmethod
    def hashes_are_sha256(cls, value: str) -> str:
        _validate_sha256(value, "hash")
        return value


class PolicyProofVerification(BaseModel):
    """Verification result for a policy proof."""

    model_config = ConfigDict(extra="forbid")

    valid: bool
    errors: list[str] = Field(default_factory=list)


def build_policy_proof(report: PolicyReport, policy: PolicyConfig) -> PolicyProof:
    """Create a tamper-evident proof for a suite policy report."""
    started = time.perf_counter()
    policy_snapshot = _policy_snapshot(policy)
    input_summary = _report_input_summary(report)
    policy_hash = _hash_json(policy_snapshot)
    input_hash = _hash_json(input_summary)
    matched = _matched_rules(report.decisions)
    proof = PolicyProof(
        source_type="suite_run",
        source_ref=report.suite_run_id,
        policy_hash=policy_hash,
        input_hash=input_hash,
        decision=_overall_decision(report),
        matched_rules=matched,
        unmatched_required_rules=_unmatched_required_rules(policy, matched),
        evaluation_time_ms=max(1, round((time.perf_counter() - started) * 1000)),
        policy_snapshot=policy_snapshot,
        input_summary=input_summary,
        signature="0" * 64,
    )
    return proof.model_copy(update={"signature": sign_policy_proof(proof)})


def build_pr_gate_policy_proof(report: PRGateReport, *, policy_id: str = "pr-gate") -> PolicyProof:
    """Create a proof for an already-computed PR gate decision."""
    started = time.perf_counter()
    policy_snapshot = {
        "policy_id": policy_id,
        "engine": "codetrials.pr.gate",
        "block_on": ["critical_security_finding", "high_security_finding", "prompt_injection"],
    }
    input_summary: dict[str, Any] = {
        "verdict": report.verdict,
        "changed_files": list(report.changed_files),
        "findings": [
            {
                "rule_id": finding.rule_id,
                "severity": finding.severity,
                "file": finding.file,
            }
            for finding in report.findings
        ],
        "injection_hits": len(report.injection_hits),
        "reasons": list(report.reasons),
    }
    matched = [
        PolicyProofRule(
            rule_id=f"pr-gate-{_slug(reason)}",
            expression_hash=_hash_json({"policy_id": policy_id, "reason": reason}),
            reason_code=_reason_code(reason),
            decision=_gate_decision(report.verdict),
        )
        for reason in report.reasons
    ]
    proof = PolicyProof(
        source_type="pr_gate",
        source_ref=policy_id,
        policy_hash=_hash_json(policy_snapshot),
        input_hash=_hash_json(input_summary),
        decision=_gate_decision(report.verdict),
        matched_rules=matched,
        unmatched_required_rules=[],
        evaluation_time_ms=max(1, round((time.perf_counter() - started) * 1000)),
        policy_snapshot=policy_snapshot,
        input_summary=input_summary,
        signature="0" * 64,
    )
    return proof.model_copy(update={"signature": sign_policy_proof(proof)})


def sign_policy_proof(proof: PolicyProof) -> str:
    """Return the deterministic signature for a proof payload."""
    payload = proof.model_dump(mode="json", exclude={"signature"})
    return _hash_json({"context": _SIGNING_CONTEXT, "payload": payload})


def verify_policy_proof(proof: PolicyProof) -> PolicyProofVerification:
    """Verify hashes and signature for a policy proof."""
    errors: list[str] = []
    if proof.policy_hash != _hash_json(proof.policy_snapshot):
        errors.append("policy_hash does not match policy_snapshot")
    if proof.input_hash != _hash_json(proof.input_summary):
        errors.append("input_hash does not match input_summary")
    if proof.signature != sign_policy_proof(proof):
        errors.append("signature does not match proof payload")
    if not proof.matched_rules and proof.decision in {"block", "require_approval"}:
        errors.append("blocking/review decision has no matched rules")
    return PolicyProofVerification(valid=not errors, errors=errors)


def load_policy_proof(path: Path) -> PolicyProof:
    """Load a policy proof from JSON."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return PolicyProof.model_validate(raw)
    except (OSError, json.JSONDecodeError, ValidationError) as error:
        raise PolicyProofError(f"invalid policy proof {path}: {error}") from error


def write_policy_proof(proof: PolicyProof, path: Path) -> Path:
    """Write a policy proof as stable JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(proof.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def explain_policy_proof(proof: PolicyProof) -> list[str]:
    """Return human-readable proof lines."""
    verification = verify_policy_proof(proof)
    lines = [
        f"Policy proof: {proof.proof_id}",
        f"Source: {proof.source_type} {proof.source_ref}",
        f"Decision: {proof.decision}",
        f"Policy hash: {proof.policy_hash}",
        f"Input hash: {proof.input_hash}",
        f"Signature: {'valid' if verification.valid else 'invalid'}",
    ]
    if proof.matched_rules:
        lines.append("Matched rules:")
        lines.extend(
            f"- {rule.rule_id}: {rule.decision} ({rule.reason_code})"
            for rule in proof.matched_rules
        )
    else:
        lines.append("Matched rules: none")
    if proof.unmatched_required_rules:
        lines.append("Unmatched required rules:")
        lines.extend(f"- {rule}" for rule in proof.unmatched_required_rules)
    if verification.errors:
        lines.append("Verification errors:")
        lines.extend(f"- {error}" for error in verification.errors)
    return lines


def _policy_snapshot(policy: PolicyConfig) -> dict[str, Any]:
    return policy.model_dump(mode="json")


def _report_input_summary(report: PolicyReport) -> dict[str, Any]:
    return {
        "suite_run_id": report.suite_run_id,
        "suite_name": report.suite_name,
        "mode": report.mode,
        "overall": report.overall,
        "decisions": [
            {
                "run_id": item.run_id,
                "agent_name": item.agent_name,
                "task_id": item.task_id,
                "attempt": item.attempt,
                "decision": item.decision,
                "block_reasons": list(item.block_reasons),
                "approval_reasons": list(item.approval_reasons),
                "risk_penalty": item.risk_penalty,
            }
            for item in report.decisions
        ],
    }


def _matched_rules(decisions: tuple[RunDecision, ...]) -> list[PolicyProofRule]:
    rules: list[PolicyProofRule] = []
    seen: set[tuple[str, str, PolicyProofDecision]] = set()
    for decision in decisions:
        for reason in decision.block_reasons:
            key = (reason, "block", "block")
            if key in seen:
                continue
            seen.add(key)
            rules.append(_rule(reason, "block", prefix="block"))
        for reason in decision.approval_reasons:
            key = (reason, "approval", "require_approval")
            if key in seen:
                continue
            seen.add(key)
            rules.append(_rule(reason, "require_approval", prefix="approval"))
    return rules


def _rule(reason: str, decision: PolicyProofDecision, *, prefix: str) -> PolicyProofRule:
    rule_id = f"{prefix}-{_slug(reason)}"
    return PolicyProofRule(
        rule_id=rule_id,
        expression_hash=_hash_json({"rule_id": rule_id, "reason": reason, "decision": decision}),
        reason_code=_reason_code(reason),
        decision=decision,
    )


def _unmatched_required_rules(
    policy: PolicyConfig, matched: list[PolicyProofRule]
) -> list[str]:
    matched_codes = {rule.reason_code for rule in matched}
    required = [
        f"block:{category}" for category in policy.block_on
    ] + [
        f"approval:{category}" for category in policy.require_approval_on
    ]
    return [item for item in required if _reason_code(item.split(":", 1)[1]) not in matched_codes]


def _overall_decision(report: PolicyReport) -> PolicyProofDecision:
    if report.blocked_count:
        return "block"
    if report.review_count:
        return "require_approval"
    if report.mode == "warn":
        return "warn" if report.decisions else "allow"
    return "allow"


def _gate_decision(verdict: str) -> PolicyProofDecision:
    if verdict == "block":
        return "block"
    if verdict == "warn":
        return "warn"
    return "allow"


def _reason_code(value: str) -> str:
    return _slug(value).upper().replace("-", "_")


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "policy-rule"


def _hash_json(value: object) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _validate_sha256(value: str, field: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(f"{field} must be a lowercase SHA-256 hex digest")


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
