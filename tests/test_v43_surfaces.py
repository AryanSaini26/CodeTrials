# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false, reportPrivateUsage=false, reportAttributeAccessIssue=false
"""v4.3 Phase 8: Exchange v2 API, Python SDK v2, standalone verifier upgrade."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.exchange import bilateral
from codetrials.exchange.api import create_exchange_api, register_exchange_v2_api
from codetrials.external_verify import _verify_artifact

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _client() -> TestClient:
    app = create_exchange_api(_REPO)
    register_exchange_v2_api(app, _REPO)
    return TestClient(app)


def test_v2_health_and_issuer() -> None:
    client = _client()
    health = client.get("/api/exchange/v2/health")
    assert health.status_code == 200 and health.json()["public_key_trust"] is True
    issuer = client.get("/api/exchange/v2/issuer")
    assert issuer.status_code == 200
    assert issuer.json()["issuer"]["issuer_id"] == "vendor-a"


def test_v2_passport_and_receipt_verify() -> None:
    client = _client()
    vendor = bilateral.build_vendor()
    passport = vendor.mint_passport()
    public_key = vendor.signer.public_material()["public_key_hex"]
    resp = client.post("/api/exchange/v2/passports/verify",
                       json={"envelope": passport, "public_key_hex": public_key})
    assert resp.status_code == 200
    assert resp.json()["passport_status"] == "valid"
    # A raw credential in the body is rejected.
    leaky = client.post("/api/exchange/v2/passports/verify", json={"access_token": "eyJ"})
    assert leaky.status_code == 422


def test_v2_admission_and_pilot_status() -> None:
    client = _client()
    admission = client.post("/api/exchange/v2/admission/evaluate", json={})
    assert admission.json()["admitted"] is True
    status = client.get("/api/exchange/v2/pilot/status")
    assert status.json()["no_shared_signing_secret"] is True
    metrics = client.get("/api/exchange/v2/metrics")
    assert metrics.status_code == 200


def test_python_sdk_v2_local_mode() -> None:
    from codetrials_exchange import ExchangeV2Client, IssuerClient, PassportClient

    v2 = ExchangeV2Client(repo_root=str(_REPO))
    assert v2.issuer()["issuer_id"] == "vendor-a"
    demo = v2.evaluate_admission()
    assert demo["admitted"] is True
    assert v2.pilot_status()["no_shared_signing_secret"] is True
    # Named client views.
    assert IssuerClient(repo_root=str(_REPO)).get()["issuer_id"] == "vendor-a"
    vendor = bilateral.build_vendor()
    passport = vendor.mint_passport()
    pub = vendor.signer.public_material()["public_key_hex"]
    verdict = PassportClient(repo_root=str(_REPO)).verify(passport, pub)
    assert verdict["passport_status"] == "valid"


def test_standalone_verifier_envelope_v2(tmp_path: Path) -> None:
    vendor = bilateral.build_vendor()
    passport = vendor.mint_passport()
    pub = vendor.signer.public_material()["public_key_hex"]
    path = tmp_path / "passport.dsse.json"
    path.write_text(json.dumps(passport), encoding="utf-8")
    # Recognized but not verified without a key.
    recognized = _verify_artifact(path)
    assert recognized.artifact_type == "codetrials-exchange-assurance-passport"
    assert not recognized.ok
    # Verified offline with the public key only.
    verified = _verify_artifact(path, public_key=pub)
    assert verified.ok
    # Wrong key fails.
    other = bilateral.build_vendor(seed=bytes(range(1, 33)))
    wrong = _verify_artifact(path, public_key=other.signer.public_material()["public_key_hex"])
    assert not wrong.ok
