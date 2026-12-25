"""Deterministic agent identity & authorization demo fixtures and demo pack (Phase 21).

Runs the full source-free identity pipeline end to end for a scenario — registry, claims,
delegation chain, authorization envelope, scope risk, temporal validity, access review, revocation
plan, policy decision, evidence bundle, signed proof, report, and check — and bundles the artifacts.
The demo pack writes these source-free artifacts to a directory. No live calls; local/demo labeled.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.identity.access_review import generate_review
from codetrials.identity.agents import ingest_fixture as agents_ingest
from codetrials.identity.authorization import build_envelope
from codetrials.identity.claims import ingest_fixture as claims_ingest
from codetrials.identity.delegations import ingest_fixture as delegations_ingest
from codetrials.identity.evidence import build_bundle
from codetrials.identity.policy import evaluate
from codetrials.identity.proof import build_proof, verify_proof
from codetrials.identity.reports import build_check, build_report, render_markdown
from codetrials.identity.revocation import build_plan
from codetrials.identity.scopes import analyze_scope
from codetrials.identity.temporal import check_validity

DEMO_SCENARIOS: tuple[str, ...] = (
    "clean-authorized",
    "overbroad-credential-block",
    "recursive-delegation-review",
    "orphaned-agent-revoke",
    "insufficient-evidence",
    "proof-tamper",
)


def _inputs(scenario: str) -> dict[str, object]:
    base: dict[str, object] = {
        "agent": {"agent_id": "agent-demo", "agent_category": "codex", "provider": "openai",
                  "runtime": "ci", "owner": "platform_team", "credential_scope": "read_only",
                  "supervision": "semi_supervised", "persistence": "session", "last_seen": "fresh",
                  "attestation": "attested"},
        "claim": {"claim_id": "claim-demo", "agent_id": "agent-demo",
                  "issuer": "platform_service", "claim_type": "workload_identity",
                  "freshness": "fresh", "confidence": "high", "attestation": "attested",
                  "signature": "verified"},
        "delegation": {"delegation_id": "del-demo", "delegator": "human_owner",
                       "delegate_agent": "agent-demo", "task_scope": "moderate", "depth": 1,
                       "delegation_type": "direct", "approval": "approved"},
        "scopes": {"task_scope": "moderate", "tool_scope": "read_only", "mcp_scope": "read_only",
                   "github_scope": "read_only", "ci_scope": "read_only", "data_scope": "read_only",
                   "time_window": "short", "approval": "approved"},
        "profile": "default",
    }
    if scenario == "overbroad-credential-block":
        cast("dict[str, object]", base["agent"])["credential_scope"] = "admin_like"
        cast("dict[str, object]", base["scopes"])["mcp_scope"] = "admin_like"
        cast("dict[str, object]", base["scopes"])["tool_scope"] = "broad"
    elif scenario == "recursive-delegation-review":
        base["delegation"] = {"delegation_id": "del-demo", "delegator": "parent_agent",
                              "delegate_agent": "agent-demo", "parent_agent": "agent-root",
                              "task_scope": "broad", "depth": 4, "delegation_type": "recursive",
                              "approval": "pending"}
    elif scenario == "orphaned-agent-revoke":
        cast("dict[str, object]", base["agent"])["last_seen"] = "stale"
        base["delegation"] = {"delegation_id": "del-demo", "delegator": "unknown",
                              "delegate_agent": "agent-demo", "approval": "missing"}
    elif scenario == "insufficient-evidence":
        base["claim"] = None
    return base


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a deterministic identity authorization demo fixture for a scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")

    inputs = _inputs(scenario)
    registry = agents_ingest({"agents": [inputs["agent"]]})
    claim_input = inputs.get("claim")
    claims = claims_ingest({"claims": [claim_input] if claim_input else []})
    chain = delegations_ingest({"delegations": [inputs["delegation"]]})
    envelope = build_envelope(
        registry, chain, scopes=cast("dict[str, object]", inputs["scopes"]),
        policy_profile=str(inputs["profile"]))
    scope = analyze_scope(envelope)
    temporal = check_validity(envelope, registry, chain)
    review = generate_review(envelope, scope, temporal, claims=claims)
    revocation = build_plan(review, scope)
    decision = evaluate(
        envelope, scope, temporal, claims=claims, chain=chain,
        profile=str(inputs["profile"]))

    artifacts: dict[str, object] = {
        "agent-registry.json": registry,
        "identity-claims.json": claims,
        "delegation-chain.json": chain,
        "authorization-envelope.json": envelope,
        "scope-risk.json": scope,
        "temporal-validity.json": temporal,
        "access-review.json": review,
        "revocation-plan.json": revocation,
        "identity-policy-decision.json": decision,
    }
    bundle = build_bundle(artifacts)
    artifacts["identity-evidence-bundle.json"] = bundle
    proof = build_proof(bundle, decision)
    if scenario == "proof-tamper":
        proof = {**proof, "evidence_bundle_hash": "deadbeef"}
    artifacts["identity-authorization-proof.json"] = proof

    report = build_report({
        "registry": registry, "envelope": envelope, "scope": scope, "temporal": temporal,
        "delegation": chain, "policy": decision, "proof": proof, "claims": claims})
    artifacts["identity-authorization-report.md"] = render_markdown(report)
    check = build_check(report)
    artifacts["identity-check.json"] = check

    return {
        "scenario": scenario,
        "artifacts": artifacts,
        "proof": proof,
        "proof_valid": verify_proof(proof),
        "recommendation": str(decision["recommendation"]),
        "check_conclusion": str(check["conclusion"]),
    }


def write_demo_pack(out_dir: Path, *, scenario: str = "clean-authorized") -> list[Path]:
    """Write the source-free demo artifacts for a scenario to a directory."""
    fixture = build_demo_fixture(scenario)
    artifacts = cast("dict[str, object]", fixture["artifacts"])
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, payload in artifacts.items():
        path = out_dir / name
        if isinstance(payload, str):
            path.write_text(payload, encoding="utf-8")
        else:
            path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        written.append(path)
    summary = {
        "scenario": scenario,
        "recommendation": fixture["recommendation"],
        "check_conclusion": fixture["check_conclusion"],
        "proof_valid": fixture["proof_valid"],
        "artifact_count": len(artifacts),
        "label": "local_demo",
    }
    summary_path = out_dir / "demo-pack-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    written.append(summary_path)
    return written
