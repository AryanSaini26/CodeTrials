# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps dashboard routes (Phase 21)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.agentops.proof import build_agentops_proof
from codetrials.agentops.store import init_layout, save_latest
from codetrials.dashboard.app import create_dashboard

_ROUTING = {"decision": "route_to_agent", "preferred_agent": "cursor", "fallback_agent": "codex",
            "confidence": "high", "reason_codes": ["AGENT_HIGH_TRUST_FOR_TASK"]}
_MONITOR = {"decision": "monitor_pause", "signals": ["ci_file_touched"], "confidence": "medium",
            "reason_codes": ["EARLY_WARNING_CI_TOUCH"]}


def _setup(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "classified-tasks.json", {"tasks": [
        {"task_id": "cttask_a", "task_category": "bugfix", "guardrail_profile": "pr_firewall"}]})
    save_latest(tmp_path, "agents.json", {"agents": [
        {"agent_id": "cursor", "provider": "cursor", "execution_mode": "cli"}]})
    save_latest(tmp_path, "benchmark-results.json", {"results": [
        {"agent_id": "cursor", "task_category": "bugfix", "correctness_status": "pass",
         "risk_status": "none"}]})
    save_latest(tmp_path, "trust-model.json", {"agent_profiles": [
        {"agent_id": "cursor", "task_category": "bugfix", "trust_level": "trust_high",
         "confidence": "high"}]})
    save_latest(tmp_path, "routing-decision.json", _ROUTING)
    save_latest(tmp_path, "shadow-decision.json", {"observed_agent": "claude-code",
                "recommended_agent": "cursor", "decision_match": False})
    save_latest(tmp_path, "monitor-result.json", _MONITOR)
    save_latest(tmp_path, "intervention.json", {"action": "pause", "requires_confirmation": True})
    proof = build_agentops_proof(routing_decision=_ROUTING, monitor_result=_MONITOR)
    save_latest(tmp_path, "agentops-proof.json", proof.to_dict())
    return tmp_path


def test_index_and_pages(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    for page in ("agentops", "agentops/tasks", "agentops/agents", "agentops/benchmarks",
                 "agentops/trust", "agentops/routing", "agentops/shadow", "agentops/monitor",
                 "agentops/interventions", "agentops/proofs", "agentops/metrics",
                 "agentops/readiness"):
        assert client.get(f"/app/{page}").status_code == 200, page
        assert client.get(f"/{page}").status_code == 200, page


def test_proof_verification_shown(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    text = client.get("/app/agentops/proofs").text
    assert "Verified: <strong>True</strong>" in text


def test_pages_have_no_forbidden_data(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    for page in ("agentops/tasks", "agentops/trust", "agentops/monitor"):
        text = client.get(f"/app/{page}").text
        assert "/Users/" not in text
        assert "prompt" not in text
