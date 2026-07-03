# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportOptionalSubscript=false
"""Tests for the AgentOps SDKs (Phase 21)."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.agentops.api import create_agentops_api
from codetrials.agentops.proof import build_agentops_proof
from codetrials.agentops.store import init_layout, save_latest

_SDK_PATH = Path(__file__).resolve().parents[1] / "sdk" / "python"
if str(_SDK_PATH) not in sys.path:
    sys.path.insert(0, str(_SDK_PATH))

from codetrials_agentops import AgentOpsClient  # noqa: E402

_ROUTING = {"decision": "route_to_agent", "reason_codes": ["AGENT_HIGH_TRUST_FOR_TASK"]}
_MONITOR = {"decision": "monitor_pause", "confidence": "medium",
            "reason_codes": ["EARLY_WARNING_CI_TOUCH"]}


class _Backed(AgentOpsClient):
    def __init__(self, client: TestClient) -> None:
        super().__init__(base_url="http://testserver")
        self._client = client

    def _get(self, path: str) -> object:  # type: ignore[override]
        return self._client.get(path).json()

    def _post(self, path: str, payload: dict[str, object] | None = None) -> object:  # type: ignore[override]
        return self._client.post(path, json=payload or {}).json()


def _sdk(tmp_path: Path) -> _Backed:
    init_layout(tmp_path)
    return _Backed(TestClient(create_agentops_api(tmp_path)))


def test_classify_and_route(tmp_path: Path) -> None:
    save_latest(tmp_path, "trust-model.json", {"trust_model_id": "cttrust_x", "agent_profiles": [
        {"agent_id": "cursor", "task_category": "bugfix", "trust_level": "trust_high",
         "confidence": "high", "recommended_guardrail_profile": "pr_firewall"}]})
    client = _sdk(tmp_path)
    task = client.classify_agentops_tasks({"task_id": "cttask_x",
        "signals": {"title_keyword_buckets": ["bugfix"], "total_files": 1}})["task"]
    assert task["task_category"] in {"bugfix", "unknown", "backend_api"}
    routed = client.route_task(task)["routing_decision"]
    assert "decision" in routed


def test_evaluate_trace_and_intervention(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    result = client.evaluate_agent_trace(
        {"session_id": "s", "secret_access_signal": True, "features_hash": "h"})
    assert result["monitor_result"]["decision"] == "monitor_block"
    intervention = client.generate_intervention(_MONITOR)["intervention"]
    assert intervention["action"] == "pause"


def test_proof_and_metrics(tmp_path: Path) -> None:
    proof = build_agentops_proof(routing_decision=_ROUTING, monitor_result=_MONITOR)
    save_latest(tmp_path, "agentops-proof.json", proof.to_dict())
    client = _sdk(tmp_path)
    fetched = client.get_agentops_proof()
    assert fetched["proof_id"] == proof.proof_id
    assert client.verify_agentops_proof(fetched)["verified"] is True
    assert "tasks_mined" in client.get_agentops_metrics()


def test_typescript_sdk_exists() -> None:
    ts = Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "agentops.ts"
    text = ts.read_text(encoding="utf-8")
    for method in ("routeTask", "evaluateAgentTrace", "getAgentOpsProof", "verifyAgentOpsProof"):
        assert method in text
    index = (Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "index.ts")
    assert "./agentops.js" in index.read_text(encoding="utf-8")
