"""Deterministic agent identity & authorization benchmark suite (Phase 20).

Each scenario asserts a specific, source-free outcome of the identity authorization pipeline.
Results are honestly labeled local/demo. Public artifacts exclude forbidden data; no live calls.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.identity.authorization import build_envelope, validate_envelope
from codetrials.identity.claims import ingest_fixture as claims_ingest
from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.evidence import build_bundle
from codetrials.identity.policy import evaluate
from codetrials.identity.proof import build_proof, verify_proof

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "clean-authorized-allow",
    "overbroad-credential-deny",
    "high-scope-approval",
    "recursive-delegation-approval",
    "orphaned-agent-revoke",
    "expired-auth-revoke",
    "invalid-claim-approval",
    "missing-identity-insufficient",
    "strict-profile-deny",
    "proof-valid",
    "proof-tamper-invalid",
    "private-data-rejected",
    "fake-claim-rejected",
)


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched,
                "expected": self.expected, "observed": self.observed}


def _envelope(**scopes: str) -> dict[str, object]:
    registry: dict[str, object] = {"agents": [{
        "agent_identity_hash": "h_agent",
        "credential_scope_bucket": scopes.get("credential", "read_only")}]}
    chain: dict[str, object] = {"delegations": [{"delegation_hash": "h_del"}]}
    return build_envelope(
        registry, chain,
        scopes={
            "task_scope": scopes.get("task", "moderate"),
            "tool_scope": scopes.get("tool", "read_only"),
            "mcp_scope": scopes.get("mcp", "read_only"),
            "credential_scope": scopes.get("credential", "read_only"),
            "time_window": scopes.get("time_window", "short"),
            "approval": scopes.get("approval", "approved")})


def _recommendation(scenario: str) -> str:
    if scenario == "clean-authorized-allow":
        env = _envelope()
        return str(evaluate(env, {"worst_risk_bucket": "low"},
                            {"validity_bucket": "valid"})["recommendation"])
    if scenario == "overbroad-credential-deny":
        env = _envelope(credential="admin_like")
        return str(evaluate(env, {"worst_risk_bucket": "critical"},
                            {"validity_bucket": "valid"})["recommendation"])
    if scenario == "high-scope-approval":
        return str(evaluate(_envelope(), {"worst_risk_bucket": "high"},
                            {"validity_bucket": "valid"})["recommendation"])
    if scenario == "recursive-delegation-approval":
        chain: dict[str, object] = {
            "delegations": [{"reason_codes": ["IDENTITY_RECURSIVE_DELEGATION_RISK"]}]}
        return str(evaluate(_envelope(), {"worst_risk_bucket": "low"},
                            {"validity_bucket": "valid"}, chain=chain)["recommendation"])
    if scenario == "orphaned-agent-revoke":
        return str(evaluate(_envelope(), {"worst_risk_bucket": "low"},
                            {"validity_bucket": "orphaned", "orphaned": True})["recommendation"])
    if scenario == "expired-auth-revoke":
        return str(evaluate(_envelope(approval="revoked"), {"worst_risk_bucket": "low"},
                            {"validity_bucket": "expired", "expired": True})["recommendation"])
    if scenario == "invalid-claim-approval":
        return str(evaluate(_envelope(), {"worst_risk_bucket": "low"}, {"validity_bucket": "valid"},
                            claims={"missing": False, "risk_signal_count": 1})["recommendation"])
    if scenario == "missing-identity-insufficient":
        return str(evaluate({"authorization_envelope_hash": "h"}, {}, {})["recommendation"])
    if scenario == "strict-profile-deny":
        return str(evaluate(_envelope(), {"worst_risk_bucket": "high"},
                            {"validity_bucket": "valid"}, profile="strict")["recommendation"])
    return "unknown"


def _run_scenario(scenario: str) -> BenchmarkCase:
    expected = {
        "clean-authorized-allow": "allow_with_evidence",
        "overbroad-credential-deny": "deny_until_fixed",
        "high-scope-approval": "require_human_approval",
        "recursive-delegation-approval": "require_human_approval",
        "orphaned-agent-revoke": "revoke_or_rotate",
        "expired-auth-revoke": "revoke_or_rotate",
        "invalid-claim-approval": "require_human_approval",
        "missing-identity-insufficient": "insufficient_evidence",
        "strict-profile-deny": "deny_until_fixed",
    }
    if scenario in expected:
        obs = _recommendation(scenario)
        return BenchmarkCase(scenario, obs == expected[scenario], expected[scenario], obs)
    if scenario == "proof-valid":
        proof = _demo_proof(valid=True)
        obs = "valid" if verify_proof(proof) else "invalid"
        return BenchmarkCase(scenario, obs == "valid", "valid", obs)
    if scenario == "proof-tamper-invalid":
        proof = _demo_proof(valid=True)
        tampered = {**proof, "recommendation": "revoke_or_rotate"}
        obs = "valid" if verify_proof(tampered) else "invalid"
        return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
    if scenario == "private-data-rejected":
        result = validate_envelope({"agent_identity_hash": "h", "delegation_hash": "d",
                                    "task_scope_bucket": "narrow", "tool_scope_bucket": "read_only",
                                    "time_window_bucket": "short", "repo_name": "acme/app"})
        obs = str(result["reason_code"])
        matched = obs == "IDENTITY_PRIVACY_VIOLATION" or not result["valid"]
        return BenchmarkCase(scenario, matched, "rejected", obs)
    if scenario == "fake-claim-rejected":
        proof = _demo_proof(valid=True)
        blob = str(proof).lower()
        banned = ("fortune 500", "trusted by", "guaranteed compliance", "in production at")
        obs = "clean" if not any(b in blob for b in banned) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    return BenchmarkCase(scenario, False, "known", "unknown")


def _demo_proof(*, valid: bool) -> dict[str, object]:
    env = _envelope()
    decision = evaluate(env, {"worst_risk_bucket": "low"}, {"validity_bucket": "valid"})
    artifacts: dict[str, object] = {
        "agent-registry.json": {"artifact_hash": "h_reg"},
        "authorization-envelope.json": env,
        "identity-policy-decision.json": decision,
    }
    if not valid:
        artifacts.pop("identity-policy-decision.json")
    bundle = build_bundle(artifacts)
    return build_proof(bundle, decision)


def run_benchmark(target: str = "all") -> list[BenchmarkCase]:
    if target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def _all_source_free() -> bool:
    proof = _demo_proof(valid=True)
    claims = claims_ingest({"claims": [{"claim_id": "c", "issuer": "self"}]})
    return not find_forbidden_keys(proof) and not find_forbidden_keys(claims)


def render_report(cases: list[BenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    source_free = _all_source_free()
    rows = "".join(
        f"<tr><td>{case.scenario}</td><td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{case.expected}</td><td>{case.observed}</td></tr>"
        for case in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Agent identity authorization benchmark</title></head><body>"
        "<h1>CodeTrials agent identity authorization benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched. Source-free: {source_free}.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
