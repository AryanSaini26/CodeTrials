# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false, reportOperatorIssue=false
"""Batch 8: Productization — demo, attack suite, API, SDK, readiness, standalone verifier."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.exchange.api import create_exchange_api
from codetrials.exchange.demo import (
    ATTACK_CASES,
    attack_suite_report,
    build_demo_fixture,
    run_attack_suite,
    write_demo_pack,
)
from codetrials.exchange.privacy import (
    assert_exchange_public_artifact,
    check_public_artifact_tree,
    find_raw_exchange_keys,
)
from codetrials.release.v4_2 import v4_2_readiness, v4_2_readiness_summary

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def test_north_star_demo_admits_and_is_source_free() -> None:
    fixture = build_demo_fixture()
    assert fixture["admitted"] is True
    assert fixture["revoked_on_degradation"] is True
    assert find_raw_exchange_keys(fixture) == []
    assert_exchange_public_artifact(fixture, source="demo.json")


def test_demo_is_deterministic() -> None:
    assert build_demo_fixture() == build_demo_fixture()


def test_attack_suite_blocks_every_scenario() -> None:
    results = run_attack_suite()
    assert len(results) == len(ATTACK_CASES)
    assert all(result.blocked for result in results), [
        r.name for r in results if not r.blocked]
    report = attack_suite_report()
    assert report["all_blocked"] is True


def test_demo_pack_passes_privacy_tree(tmp_path: Path) -> None:
    out = write_demo_pack(tmp_path / "pack")
    check = check_public_artifact_tree(out, label="test_demo_pack")
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def _client() -> TestClient:
    return TestClient(create_exchange_api(_REPO))


def test_api_reasons_and_demo() -> None:
    client = _client()
    reasons = client.get("/api/exchange/v1/reasons")
    assert reasons.status_code == 200
    assert "allow" in reasons.json()["admission_decisions"]
    demo = client.get("/api/exchange/v1/demo")
    assert demo.status_code == 200
    assert demo.json()["demo"]["admitted"] is True


def test_api_attack_suite_and_verify() -> None:
    client = _client()
    suite = client.get("/api/exchange/v1/attack-suite")
    assert suite.json()["attack_suite"]["all_blocked"] is True

    fixture = build_demo_fixture()
    receipt = fixture["admission_decision"]["receipt"]
    verify = client.post("/api/exchange/v1/verify", json=receipt)
    assert verify.status_code == 200
    assert verify.json()["signature_ok"] is True

    # A raw credential is rejected before any verification runs.
    leaky = client.post("/api/exchange/v1/verify", json={"raw_credential": "eyJhbGciOi"})
    assert leaky.status_code == 422


def test_python_sdk_local_mode() -> None:
    from codetrials_exchange import ExchangeClient

    client = ExchangeClient(repo_root=str(_REPO))
    assert "allow" in client.reasons()["admission_decisions"]
    assert client.demo()["admitted"] is True
    assert client.attack_suite()["all_blocked"] is True
    fixture = build_demo_fixture()
    verdict = client.verify(fixture["trust_bundle"])
    assert verdict["artifact_type"] == "trust_bundle"
    assert verdict["signature_ok"] is True


def test_python_sdk_rejects_raw_credentials() -> None:
    from codetrials_exchange import ExchangeClient, ExchangeSDKError

    try:
        ExchangeClient(repo_root=str(_REPO)).verify({"raw_credential": "eyJhbGciOi"})
    except ExchangeSDKError:
        return
    raise AssertionError("SDK did not reject a raw credential")


def test_standalone_verifier_recognizes_demo_trust_bundle(tmp_path: Path) -> None:
    import json

    from codetrials.external_verify import _verify_artifact

    bundle = build_demo_fixture()["trust_bundle"]
    path = tmp_path / "trust-bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    result = _verify_artifact(path)
    assert result.ok
    assert result.artifact_type == "codetrials-exchange-trust-bundle"


def test_readiness_reports_pass() -> None:
    checks = v4_2_readiness(_REPO)
    summary = v4_2_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    assert summary["ok"] >= 40
