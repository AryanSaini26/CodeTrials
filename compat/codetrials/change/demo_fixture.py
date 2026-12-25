"""Deterministic change assurance demo fixtures (Phase 14).

Runs the whole change assurance pipeline over deterministic, source-free inputs — no external calls,
no disk scan. Each scenario returns every artifact plus a signed proof and the expected
recommendation. Reused by the benchmark suite and the demo pack.
"""

from __future__ import annotations

from codetrials.change import conflicts as conflicts_mod
from codetrials.change import context as context_mod
from codetrials.change import evidence as evidence_mod
from codetrials.change import policy as policy_mod
from codetrials.change import provenance as provenance_mod
from codetrials.change import record as record_mod
from codetrials.change import scanner as scanner_mod
from codetrials.change.common import sign_canonical
from codetrials.change.proof import build_proof, proof_from_dict, verify_proof
from codetrials.change.report import build_report_data, render_html

DEMO_SCENARIOS: tuple[str, ...] = (
    "agentic-change-assurance",
    "clean-approved",
    "scanner-critical-blocked",
    "mcp-network-tool-review",
    "adr-critical-blocked",
    "trust-gap-review",
    "coactive-cross-agent-conflict-review",
    "ci-failed-review",
    "scanner-missing-insufficient",
    "proof-tamper",
)


def _signed(payload: dict[str, object]) -> dict[str, object]:
    body = {k: v for k, v in payload.items() if k != "signature"}
    return {**body, "signature": sign_canonical(body)}


def _area_files(*, mcp: str, gateway: str, adr: str, trust: str) -> dict[str, dict[str, object]]:
    store = "\n".join(
        '{"event": {"session_hash": "s1", "trace_id": "t1", "tool_category": "network", '
        '"permission_category": "network_access"}}'
        for _ in range(2))
    incidents = [] if adr == "none" else [{"severity": adr}]
    gaps = [] if trust == "none" else [{"severity": trust}]
    return {
        "sensor": {"sensor-event-store.jsonl": store, "mcp-auth-check.json": {"risk_bucket": mcp},
                   "sensor-proof.json": _signed({"proof_id": "ctsensorpf_demo"})},
        "gateway": {"call-decision.json": {"decision_category": gateway},
                    "gateway-proof.json": _signed({"proof_id": "ctgwpf_demo"})},
        "adr": {"adr-incidents.json": {"incidents": incidents},
                "adr-proof.json": _signed({"proof_id": "ctadrpf_demo"})},
        "trust": {"gap-analysis.json": {"gaps": gaps},
                  "trust-proof.json": _signed({"proof_id": "cttrustpf_demo"})},
    }


def _scenario_inputs(scenario: str) -> dict[str, object]:
    """Return the pipeline inputs for a scenario."""
    base_record = {
        "change_id": "chg-demo-1", "pr_number": 1, "change_type": "bugfix",
        "agent_category": "claude_code", "session": "sess-demo", "source_system": "github",
        "author": "agent", "lines_changed": 120, "touched_surface": "moderate",
        "ci_status": "passed", "review_status": "pending", "sensitive_area": "medium",
        "label": "local_demo"}
    clean_scanner = [{"scanner": "snyk", "status": "passed", "issue_count": 0,
                      "highest_severity": "none", "freshness": "fresh"}]
    presets: dict[str, dict[str, object]] = {
        "clean-approved": {
            "scanner": clean_scanner, "mcp": "low", "gateway": "allow", "adr": "none",
            "trust": "none", "conflicts": None},
        "scanner-critical-blocked": {
            "scanner": [{"scanner": "codeql", "status": "failed", "issue_count": 9,
                         "highest_severity": "critical"}],
            "mcp": "low", "gateway": "allow", "adr": "none", "trust": "none", "conflicts": None},
        "mcp-network-tool-review": {
            "scanner": clean_scanner, "mcp": "high", "gateway": "approval_required", "adr": "none",
            "trust": "none", "conflicts": None},
        "adr-critical-blocked": {
            "scanner": clean_scanner, "mcp": "low", "gateway": "allow", "adr": "critical",
            "trust": "none", "conflicts": None},
        "trust-gap-review": {
            "scanner": clean_scanner, "mcp": "low", "gateway": "allow", "adr": "none",
            "trust": "critical", "conflicts": None},
        "coactive-cross-agent-conflict-review": {
            "scanner": clean_scanner, "mcp": "low", "gateway": "allow", "adr": "none",
            "trust": "none",
            "conflicts": {"coactive_changes_present": True, "cross_agent_overlap": "high"}},
        "ci-failed-review": {
            "scanner": clean_scanner, "mcp": "low", "gateway": "allow", "adr": "none",
            "trust": "none", "conflicts": None, "ci_status": "failed"},
        "scanner-missing-insufficient": {
            "scanner": {"scanners": []}, "mcp": "low", "gateway": "allow", "adr": "none",
            "trust": "none", "conflicts": None},
    }
    if scenario in presets:
        preset = presets[scenario]
    elif scenario in ("agentic-change-assurance", "proof-tamper"):
        preset = presets["mcp-network-tool-review"]
    else:
        preset = presets["clean-approved"]
    preset = dict(preset)
    ci_override = preset.get("ci_status")
    if ci_override:
        base_record = {**base_record, "ci_status": str(ci_override)}
    preset["record"] = base_record
    return preset


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a deterministic change assurance demo fixture for a scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")

    inputs = _scenario_inputs(scenario)
    record = record_mod.ingest_fixture(inputs["record"])
    scanner = scanner_mod.ingest_fixture(inputs["scanner"])
    area_files = _area_files(
        mcp=str(inputs["mcp"]), gateway=str(inputs["gateway"]), adr=str(inputs["adr"]),
        trust=str(inputs["trust"]))
    context = context_mod.link_context(area_files, change_hash=str(record["change_hash"]))
    conflicts = conflicts_mod.analyze_conflicts(inputs["conflicts"])
    decision = policy_mod.evaluate_policy(record, scanner, context, conflicts)

    artifacts: dict[str, object] = {
        "change-record.json": record,
        "scanner-evidence.json": scanner,
        "agentic-context.json": context,
        "coactive-change-risk.json": conflicts,
        "change-policy-decision.json": decision,
    }
    bundle = evidence_mod.build_bundle(artifacts)
    artifacts["change-evidence-bundle.json"] = bundle
    prov = provenance_mod.export_provenance(artifacts)
    artifacts["agentic-change-provenance.json"] = prov
    report_data = build_report_data(artifacts, proof_valid=True)
    artifacts["change-assurance-report.html"] = render_html(report_data)

    proof = build_proof(artifacts)
    proof_dict = proof.to_dict()
    if scenario == "proof-tamper":
        proof_dict = {**proof_dict, "evidence_bundle_hash": "deadbeef"}
    proof_valid = verify_proof(proof_from_dict(proof_dict))

    return {
        "scenario": scenario,
        "artifacts": artifacts,
        "proof": proof_dict,
        "proof_valid": proof_valid,
        "recommendation": str(decision["recommendation"]),
        "expected_recommendation": _expected(scenario, str(decision["recommendation"])),
    }


def _expected(scenario: str, actual: str) -> str:
    mapping = {
        "clean-approved": "approve_with_evidence",
        "scanner-critical-blocked": "block_until_fixed",
        "mcp-network-tool-review": "require_human_review",
        "adr-critical-blocked": "block_until_fixed",
        "trust-gap-review": "require_human_review",
        "coactive-cross-agent-conflict-review": "require_human_review",
        "ci-failed-review": "require_human_review",
        "scanner-missing-insufficient": "insufficient_evidence",
    }
    return mapping.get(scenario, actual)


def artifact_recommendation(fixture: dict[str, object]) -> str:
    return str(fixture.get("recommendation", "unknown"))
