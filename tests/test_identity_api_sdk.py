# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false
"""Batch 12: identity API and SDK surfaces."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.identity.api import create_identity_api
from codetrials.identity.authorization import build_envelope
from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.evidence import build_bundle
from codetrials.identity.policy import evaluate
from codetrials.identity.proof import build_proof
from codetrials.identity.store import init_layout, save_latest
from tests.git_helpers import create_repository

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _seed(root: Path) -> None:
    init_layout(root)
    registry = {"agent_count": 2, "agents": [
        {"agent_identity_hash": "h_agent", "credential_scope_bucket": "read_only"}]}
    chain = {"delegations": [{"delegation_hash": "h_del"}]}
    envelope = build_envelope(
        registry, chain,
        scopes={"task_scope": "moderate", "tool_scope": "read_only", "time_window": "short",
                "approval": "approved"})
    scope = {"worst_risk_bucket": "low", "finding_count": 0, "findings": []}
    temporal = {"validity_bucket": "valid"}
    decision = evaluate(envelope, scope, temporal)
    bundle = build_bundle({
        "agent-registry.json": registry,
        "authorization-envelope.json": envelope,
        "identity-policy-decision.json": decision})
    proof = build_proof(bundle, decision)
    save_latest(root, "agent-registry.json", registry)
    save_latest(root, "authorization-envelope.json", envelope)
    save_latest(root, "scope-risk.json", scope)
    save_latest(root, "temporal-validity.json", temporal)
    save_latest(root, "identity-policy-decision.json", decision)
    save_latest(root, "identity-evidence-bundle.json", bundle)
    save_latest(root, "identity-authorization-proof.json", proof)


def _assert_public(payload: object) -> None:
    assert find_forbidden_keys(payload if isinstance(payload, dict) else {}) == []


def test_api_health_and_report(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_identity_api(root))

    health = client.get("/api/identity/v1/health")
    assert health.status_code == 200
    _assert_public(health.json())

    report = client.get("/api/identity/v1/report")
    assert report.status_code == 200
    body = report.json()
    assert body["recommendation"] == "allow_with_evidence"
    _assert_public(body)


def test_api_latest_and_proof_verify(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_identity_api(root))

    latest = client.get("/api/identity/v1/latest/authorization-envelope.json")
    assert latest.status_code == 200
    _assert_public(latest.json())

    missing = client.get("/api/identity/v1/latest/not-a-file.json")
    assert missing.status_code == 404

    verify = client.get("/api/identity/v1/proof/verify")
    assert verify.status_code == 200
    assert verify.json()["verified"] is True


def test_api_feed_and_auth(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_identity_api(root, token="secret"))

    unauth = client.post("/api/identity/v1/feeds/gateway")
    assert unauth.status_code == 401

    ok = client.post(
        "/api/identity/v1/feeds/gateway", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200
    assert ok.json()["feed"]["feed_target"] == "gateway"

    bad_target = client.post(
        "/api/identity/v1/feeds/nope", headers={"Authorization": "Bearer secret"})
    assert bad_target.status_code == 404


def test_python_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_identity import IdentityClient

    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = IdentityClient(repo_root=str(root))

    assert client.get_health()["artifact"] == "identity_health"
    assert client.get_report()["report"]["recommendation"] == "allow_with_evidence"
    latest = client.get_latest("identity-policy-decision.json")
    assert latest["artifact_name"] == "identity-policy-decision.json"
    assert client.verify_proof()["verified"] is True
    feed = client.build_feed("change")
    assert feed["feed"]["feed_target"] == "change"
    _assert_public(feed)


def test_python_sdk_errors(tmp_path: Path) -> None:
    from codetrials_identity import IdentityClient, IdentitySDKError

    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = IdentityClient(repo_root=str(root))
    try:
        client.get_latest("not-an-artifact.json")
    except IdentitySDKError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected IdentitySDKError")

    remote = IdentityClient(base_url="http://localhost:9/api")
    assert remote.repo_root is None


def test_api_responses_are_json_serializable(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_identity_api(root))
    for path in ("/api/identity/v1/health", "/api/identity/v1/report"):
        json.dumps(client.get(path).json())
