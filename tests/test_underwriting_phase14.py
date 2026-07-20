"""Phase 14: API, SDK, verifier, frontend metadata, commercial package, readiness."""
# pyright: reportPrivateUsage=false, reportUnknownVariableType=false, reportUnknownMemberType=false

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from fastapi.testclient import TestClient

from codetrials.external_verify import _verify_artifact
from codetrials.underwriting import (
    UNDERWRITING_API_AREAS,
    UnderwritingClient,
    build_contribution_consent,
    build_underwriting_commercial_offers,
    create_underwriting_api,
    deidentify_contribution,
    recommended_underwriting_pilot,
    sign_contribution,
    underwriting_frontend_routes,
    underwriting_readiness,
    verify_underwriting_artifact,
)


def test_underwriting_api_exposes_source_free_release_surface(tmp_path: Path) -> None:
    api = create_underwriting_api(tmp_path)
    client = TestClient(api)

    index = client.get("/api/underwriting/v1")
    readiness = client.get("/api/underwriting/v1/readiness")
    conformance = client.get("/api/underwriting/v1/conformance", params={"target": "privacy"})
    offers = client.get("/api/underwriting/v1/commercial-offers")
    routes = client.get("/api/underwriting/v1/frontend-routes")
    area = client.get("/api/underwriting/v1/submissions")
    missing = client.get("/api/underwriting/v1/not-a-real-area")

    assert index.status_code == 200
    index_payload = cast("dict[str, object]", index.json())
    readiness_payload = cast("dict[str, object]", readiness.json())
    readiness_summary = cast("dict[str, int]", readiness_payload["summary"])
    conformance_payload = cast("dict[str, object]", conformance.json())
    conformance_counts = cast("dict[str, int]", conformance_payload["scenario_counts"])
    offers_payload = cast("dict[str, object]", offers.json())
    routes_payload = cast("dict[str, object]", routes.json())
    area_payload = cast("dict[str, object]", area.json())

    assert set(cast("list[str]", index_payload["areas"])) == set(UNDERWRITING_API_AREAS)
    assert readiness.status_code == 200
    assert readiness_summary["fail"] >= 1
    assert conformance.status_code == 200
    assert conformance_counts["privacy"] > 0
    assert offers.status_code == 200
    assert len(cast("list[object]", offers_payload["offers"])) == 5
    assert routes.status_code == 200
    assert len(cast("list[object]", routes_payload["routes"])) >= 10
    assert area.status_code == 200
    assert area_payload["human_decision_boundary"] == (
        "insurance_decisions_remain_external_human_actions"
    )
    assert missing.status_code == 404


def test_underwriting_api_token_guard(tmp_path: Path) -> None:
    client = TestClient(create_underwriting_api(tmp_path, token="local-token"))

    denied = client.get("/api/underwriting/v1")
    allowed = client.get("/api/underwriting/v1", headers={"Authorization": "Bearer local-token"})

    assert denied.status_code == 401
    assert allowed.status_code == 200


def test_underwriting_sdk_facade_returns_local_source_free_payloads(tmp_path: Path) -> None:
    client = UnderwritingClient(tmp_path)

    readiness = client.readiness()
    conformance = client.conformance("recovery")
    offers = client.commercial_offers()
    pilot = client.recommended_pilot()
    routes = client.frontend_routes()

    readiness_summary = cast("dict[str, int]", readiness["summary"])
    conformance_counts = cast("dict[str, int]", conformance["scenario_counts"])

    assert readiness_summary["fail"] >= 1
    assert conformance_counts == {"recovery": 8}
    assert len(offers) == 5
    assert pilot["status"] == "planning_hypothesis"
    assert any(route["route"] == "/risk-network/benchmarks" for route in routes)


def test_underwriting_verifier_and_external_verify_recognize_signed_contribution(
    tmp_path: Path,
) -> None:
    contribution = sign_contribution(
        consent=build_contribution_consent(),
        deidentified=deidentify_contribution({"testing": "passed"}),
        source_category="testing",
        provenance="synthetic",
    )
    path = tmp_path / "contribution.json"
    path.write_text(json.dumps(contribution.to_public_dict()), encoding="utf-8")

    direct = verify_underwriting_artifact(path)
    external = _verify_artifact(path)

    assert direct.ok is True
    assert direct.artifact_type == "codetrials-underwriting-data-contribution"
    assert external.ok is True
    assert external.artifact_type == "codetrials-underwriting-data-contribution"


def test_underwriting_verifier_fails_private_or_unknown_artifacts(tmp_path: Path) -> None:
    private_path = tmp_path / "private.json"
    unknown_path = tmp_path / "unknown.json"
    private_path.write_text(
        json.dumps({"schema_version": "4.7", "email": "private@example.invalid"}),
        encoding="utf-8",
    )
    unknown_path.write_text(json.dumps({"schema_version": "4.7", "kind": "unknown"}))

    private_result = verify_underwriting_artifact(private_path)
    unknown_result = verify_underwriting_artifact(unknown_path)

    assert private_result.ok is False
    assert private_result.artifact_type == "codetrials-underwriting-private-or-regulated"
    assert unknown_result.ok is False
    assert unknown_result.artifact_type == "codetrials-underwriting-unknown"


def test_commercial_offers_and_frontend_routes_keep_required_boundaries() -> None:
    offers = build_underwriting_commercial_offers()
    pilot = recommended_underwriting_pilot()
    routes = underwriting_frontend_routes()

    assert {offer.offer_id for offer in offers} == {
        "agent-insurability-readiness-assessment",
        "broker-mga-evidence-pilot",
        "underwriting-workbench-pilot",
        "portfolio-risk-intelligence-pilot",
        "data-consortium-design-partner-offer",
    }
    assert all(offer.fabricated_customer_claim is False for offer in offers)
    assert all(offer.binding_insurance_claim is False for offer in offers)
    human_commitments = cast("list[str]", pilot["human_commitments_required"])
    assert "annual_workbench_decision" in human_commitments
    assert {route.route for route in routes} >= {
        "/underwriting",
        "/portfolio-risk/scenarios",
        "/claims-evidence",
        "/risk-network/benchmarks",
    }


def test_readiness_includes_phase14_release_surface_checks() -> None:
    checks = underwriting_readiness(Path.cwd())
    names = {check.name: check.status for check in checks}

    assert names["technical: consent data network documented"] == "ok"
    assert names["technical: partner workspace documented"] == "ok"
    assert names["technical: conformance suite documented"] == "ok"
    assert names["technical: API SDK verifier modules"] == "ok"
