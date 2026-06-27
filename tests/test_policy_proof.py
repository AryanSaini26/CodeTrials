from __future__ import annotations

import json
from pathlib import Path

import pytest
from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.policy import (
    PolicyConfig,
    build_policy_proof,
    build_pr_gate_policy_proof,
    evaluate_policy,
    explain_policy_proof,
    load_policy_proof,
    verify_policy_proof,
    write_policy_proof,
)
from codetrials.pr.gate import analyze_pr
from tests.git_helpers import create_repository
from tests.test_trust import trust_history

runner = CliRunner()


def test_policy_proof_roundtrip_and_verify(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    policy = PolicyConfig(mode="block")
    report = evaluate_policy(history, "suite-trust", policy)

    proof = build_policy_proof(report, policy)
    path = write_policy_proof(proof, tmp_path / "policy-proof.json")
    loaded = load_policy_proof(path)
    verification = verify_policy_proof(loaded)
    explanation = explain_policy_proof(loaded)

    assert loaded.policy_proof_version == "1.0"
    assert loaded.decision == "block"
    assert loaded.policy_hash
    assert loaded.input_hash
    assert verification.valid
    assert any("Decision: block" in line for line in explanation)
    assert any(rule.reason_code == "SECRET_DETECTED" for rule in loaded.matched_rules)


def test_policy_proof_tampering_fails_verification(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    policy = PolicyConfig(mode="block")
    proof = build_policy_proof(evaluate_policy(history, "suite-trust", policy), policy)
    path = write_policy_proof(proof, tmp_path / "policy-proof.json")

    data = json.loads(path.read_text(encoding="utf-8"))
    data["decision"] = "allow"
    path.write_text(json.dumps(data), encoding="utf-8")

    verification = verify_policy_proof(load_policy_proof(path))

    assert not verification.valid
    assert "signature" in " ".join(verification.errors)


def test_pr_gate_policy_proof_records_gate_reasons() -> None:
    diff = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1 +1,2 @@
 print("ok")
+eval(user_input)
"""

    proof = build_pr_gate_policy_proof(analyze_pr(diff), policy_id="fixture-pr")

    assert proof.source_type == "pr_gate"
    assert proof.decision == "block"
    assert verify_policy_proof(proof).valid
    assert proof.matched_rules


def test_policy_proof_cli_latest_verify_and_explain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = create_repository(tmp_path / "repo")
    trust_history(repo)
    monkeypatch.chdir(repo)
    out = repo / "policy-proof.json"

    generated = runner.invoke(app, ["policy", "proof", "latest", "--out", str(out)])
    verified = runner.invoke(app, ["policy", "proof", "verify", str(out)])
    explained = runner.invoke(app, ["policy", "proof", "explain", str(out)])

    assert generated.exit_code == 0
    assert out.is_file()
    assert "Decision:" in generated.stdout
    assert verified.exit_code == 0
    assert "verified" in verified.stdout
    assert explained.exit_code == 0
    assert "Policy proof:" in unstyle(explained.stdout)
