# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 4: Assurance run engine, ledger, trend, schedules, hash chain."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.contracts import run as run_mod
from codetrials.contracts import schedule as schedule_mod
from codetrials.contracts import store
from codetrials.contracts import trend as trend_mod
from codetrials.contracts.common import sign_canonical
from codetrials.contracts.privacy import assert_contract_public_artifact, find_raw_contract_keys
from codetrials.contracts.profiles import build_contract


def _seed(root: Path, area: str, *, valid: bool = True, risk: str = "low") -> None:
    latest = root / ".codetrials" / area / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    body = {"proof_status": "valid" if valid else "invalid", "overall_risk_bucket": risk}
    signed = {**body, "proof_signature": sign_canonical(body)} if valid else body
    name = {"control-tower": "control-tower-proof.json", "identity": "identity-proof.json",
            "mcp-trust": "mcp-trust-proof.json", "change": "change-proof.json",
            "live": "live-proof.json"}.get(area, "proof.json")
    (latest / name).write_text(json.dumps(signed), encoding="utf-8")


def _seed_github_only(root: Path, **kw: object) -> None:
    for area in ("identity", "change", "live", "control-tower"):
        _seed(root, area, **kw)  # type: ignore[arg-type]


def test_run_all_met_when_low_risk(tmp_path: Path) -> None:
    _seed_github_only(tmp_path, risk="low")
    run = run_mod.run_contract(tmp_path, build_contract("github-only"))
    assert run["contract_status"] == "healthy"
    assert run["breached_count"] == 0
    assert_contract_public_artifact(run, source="assurance-run.json")
    assert find_raw_contract_keys(run) == []


def test_run_breached_on_invalid_proof(tmp_path: Path) -> None:
    _seed(tmp_path, "identity")
    _seed(tmp_path, "change", valid=False)
    _seed(tmp_path, "live")
    _seed(tmp_path, "control-tower")
    run = run_mod.run_contract(tmp_path, build_contract("github-only"))
    assert run["contract_status"] == "breached"
    assert run["breached_count"] >= 1


def test_run_insufficient_when_missing(tmp_path: Path) -> None:
    run = run_mod.run_contract(tmp_path, build_contract("github-only"))
    assert run["contract_status"] == "insufficient_evidence"


def test_run_is_idempotent(tmp_path: Path) -> None:
    _seed_github_only(tmp_path, risk="low")
    contract = build_contract("github-only")
    a = run_mod.run_contract(tmp_path, contract)["result_hash"]
    b = run_mod.run_contract(tmp_path, contract)["result_hash"]
    assert a == b


def test_run_and_record_appends_ledger_and_chains(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    _seed_github_only(tmp_path, risk="low")
    contract = build_contract("github-only")
    first = run_mod.run_and_record(tmp_path, contract)
    assert first["previous_run_hash"] == "none"
    _seed(tmp_path, "change", valid=False)  # degrade
    second = run_mod.run_and_record(tmp_path, contract)
    assert second["previous_run_hash"] == first["result_hash"]
    ledger = store.load_latest(tmp_path, "result-ledger.json")
    chain = run_mod.verify_chain(ledger)
    assert chain["chain_valid"] is True
    assert chain["entry_count"] == 2


def test_broken_chain_detected(tmp_path: Path) -> None:
    ledger = {"entries": [
        {"result_hash": "a", "previous_run_hash": "none"},
        {"result_hash": "b", "previous_run_hash": "tampered"}]}
    chain = run_mod.verify_chain(ledger)
    assert chain["chain_valid"] is False
    assert chain["broken_links"] == 1


def test_trend_degraded_and_digest(tmp_path: Path) -> None:
    ledger = {"entries": [
        {"contract_status": "healthy", "insufficient_evidence_count": 0},
        {"contract_status": "breached", "insufficient_evidence_count": 1}]}
    trend = trend_mod.build_trend(ledger)
    assert trend["direction"] == "degraded"
    assert "newly_breached" in trend["trend_categories"]
    assert "evidence_became_stale" in trend["trend_categories"]
    digest = trend_mod.build_digest(
        {"contract_status": "breached", "breached_count": 1}, trend)
    assert digest["contract_status"] == "breached"
    assert_contract_public_artifact(digest, source="digest.json")


def test_schedule_templates(tmp_path: Path) -> None:
    for freq in ("daily", "weekly", "monthly", "quarterly"):
        template = schedule_mod.default_template(freq)
        assert schedule_mod.validate_schedule(template)["valid"]
        assert template["runs_background_daemon"] is False
    gha = schedule_mod.github_actions_template("weekly")
    assert "codetrials contract run latest" in gha
    assert "${{ secrets" not in gha
    bad = schedule_mod.default_template("weekly")
    bad["runs_background_daemon"] = True
    assert not schedule_mod.validate_schedule(bad)["valid"]
