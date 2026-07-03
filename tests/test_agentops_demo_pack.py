# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps demo pack generator (Phase 24)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.agentops.demo_pack import DemoPackError, generate_demo_pack
from codetrials.agentops.proof import proof_from_dict, verify_agentops_proof

_ROOT = Path(__file__).resolve().parents[1]


def test_generate_demo_pack_layout(tmp_path: Path) -> None:
    out = generate_demo_pack("trust-router-early-warning", tmp_path / "demo", repo_root=_ROOT)
    for name in ("README.md", "01-tasks.json", "02-classified-tasks.json", "03-agents.json",
                 "04-benchmark-manifest.json", "05-benchmark-results.json", "06-trust-model.json",
                 "07-routing-policy.yaml", "08-routing-decision.json", "09-shadow-decision.json",
                 "10-trace-summary.json", "11-prefix-features.json", "12-monitor-result.json",
                 "13-intervention.json", "14-agentops-proof.json", "15-agentops-report.html",
                 "16-pr-comment.md", "17-check-run.json", "18-dashboard-walkthrough.md",
                 "demo-script-3min.md", "demo-script-10min.md", "architecture.md"):
        assert (out / name).is_file(), name
    assert (out / "screenshots" / "README.md").is_file()


def test_demo_pack_proof_verifies(tmp_path: Path) -> None:
    out = generate_demo_pack("trust-router-early-warning", tmp_path / "demo", repo_root=_ROOT)
    proof_raw = json.loads((out / "14-agentops-proof.json").read_text(encoding="utf-8"))
    assert verify_agentops_proof(proof_from_dict(proof_raw)) is True


def test_demo_pack_monitor_flags_risky(tmp_path: Path) -> None:
    out = generate_demo_pack("trust-router-early-warning", tmp_path / "demo", repo_root=_ROOT)
    monitor = json.loads((out / "12-monitor-result.json").read_text(encoding="utf-8"))
    assert monitor["decision"] in {"monitor_pause", "monitor_block"}
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "Proof verified: **True**" in readme
    assert "Demo data" in readme


def test_unknown_scenario_raises(tmp_path: Path) -> None:
    with pytest.raises(DemoPackError):
        generate_demo_pack("nope", tmp_path / "demo", repo_root=_ROOT)


def test_demo_pack_public_safe(tmp_path: Path) -> None:
    out = generate_demo_pack("trust-router-early-warning", tmp_path / "demo", repo_root=_ROOT)
    combined = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in out.iterdir() if p.is_file()
    )
    for forbidden in ("/Users/", "orders.py", "src/auth", "diff --git", "negative quantities"):
        assert forbidden not in combined
