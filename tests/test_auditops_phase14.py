# pyright: reportPrivateUsage=false, reportUnknownArgumentType=false
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from fastapi.testclient import TestClient

from codetrials.auditops.api import create_app
from codetrials.auditops.dashboard import render_dashboard
from codetrials.auditops.sdk import AuditOpsClient
from codetrials.auditops.surfaces import (
    build_auditops_demo_summary,
    build_commercial_offers,
    frontend_routes,
)
from codetrials.external_verify import _verify_artifact


def test_auditops_api_exposes_required_source_free_areas(tmp_path: Path) -> None:
    client = TestClient(create_app(tmp_path))
    response = client.get("/api/auditops/v1")

    assert response.status_code == 200
    payload = response.json()
    areas = payload["areas"]
    assert {
        "engagement",
        "scope",
        "frameworks",
        "test_plans",
        "runs",
        "evidence",
        "reviews",
        "findings",
        "remediation",
        "re_tests",
        "records",
        "cycles",
        "partners",
        "buyer_verification",
        "underwriting_export",
        "readiness",
    } <= set(areas)
    assert "certified" not in json.dumps(payload).lower()

    area = client.get("/api/auditops/v1/records")
    missing = client.get("/api/auditops/v1/not-real")
    assert area.status_code == 200
    assert missing.status_code == 404


def test_auditops_python_sdk_and_typescript_surface_share_semantics(tmp_path: Path) -> None:
    sdk = AuditOpsClient(tmp_path)
    summary = sdk.summary()
    ts_definition = Path("sdk/typescript/dist/auditops.d.ts").read_text(encoding="utf-8")
    ts_runtime = Path("sdk/typescript/dist/auditops.js").read_text(encoding="utf-8")
    ts_index = Path("sdk/typescript/dist/index.d.ts").read_text(encoding="utf-8")

    assert sdk.area("records")["artifact_type"] == "codetrials-auditops-technical-testing-record"
    assert len(sdk.commercial_offers()) == 4
    assert len(sdk.frontend_routes()) == 12
    assert "AuditOpsClient" in ts_definition
    assert "commercialOffers" in ts_definition
    assert "/api/auditops/v1" in ts_runtime
    assert "./auditops.js" in ts_index
    assert summary["schema_version"] == "4.6"


def test_auditops_dashboard_and_commercial_package_are_bounded(tmp_path: Path) -> None:
    summary = build_auditops_demo_summary(tmp_path)
    html = render_dashboard(summary)
    offers = build_commercial_offers()
    routes = frontend_routes()

    assert "CodeTrials AuditOps" in html
    assert "No certification" in html
    assert {offer.offer_id for offer in offers} == {
        "vendor-readiness-assessment",
        "auditor-partner-pilot",
        "consultancy-partner-pilot",
        "enterprise-continuous-testing-pilot",
    }
    assert [route["label"] for route in routes] == [
        "engagement",
        "scope",
        "plan",
        "execution",
        "evidence",
        "review",
        "findings",
        "remediation",
        "re-test",
        "record",
        "quarterly cycle",
        "partner portfolio",
    ]


def test_external_verifier_supports_auditops_phase14_artifacts(tmp_path: Path) -> None:
    summary = build_auditops_demo_summary(tmp_path)
    areas = cast("dict[str, object]", summary["areas"])
    review = cast("dict[str, object]", areas["reviews"])
    remediation = cast("dict[str, object]", areas["remediation"])
    artifacts = {
        "scope.json": areas["scope"],
        "execution.json": areas["runs"],
        "reviewer.json": review["judgment"],
        "record.json": areas["records"],
        "buyer.json": areas["buyer_verification"],
        "underwriting.json": areas["underwriting_export"],
    }
    # Keep remediation visible in the assertion set; the verifier intentionally supports
    # completed records/packages, while remediation remains part of the API surface.
    assert cast("dict[str, object]", remediation["evidence"])["closure_allowed"] is True

    results = {}
    for name, artifact in artifacts.items():
        path = tmp_path / name
        path.write_text(json.dumps(artifact), encoding="utf-8")
        result = _verify_artifact(path)
        results[name] = result

    assert all(result.ok for result in results.values())
    assert results["scope.json"].artifact_type == "codetrials-auditops-scope-record"
    assert results["execution.json"].artifact_type == "codetrials-auditops-execution-proof"
    assert results["reviewer.json"].artifact_type == "codetrials-auditops-reviewer-action"
    assert results["buyer.json"].artifact_type == "codetrials-auditops-buyer-summary"
    assert (
        results["underwriting.json"].artifact_type
        == "codetrials-auditops-underwriting-evidence-package"
    )
