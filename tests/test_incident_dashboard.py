# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from codetrials.incident import (
    build_attribution,
    build_causal_graph,
    build_incident_impact,
    build_incident_proof,
    build_policy_update_plan,
    build_recovery_plan,
    build_timeline,
    classify_incident_failure,
    generate_followups,
    link_release_file,
    load_incident_signal_file,
    save_attribution,
    save_causal_graph,
    save_failure_classification,
    save_followups,
    save_impact,
    save_incident_proof,
    save_incident_signal,
    save_incident_timeline,
    save_policy_update_plan,
    save_postmortem,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    verify_recovery,
)
from tests.git_helpers import create_repository

INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _save_dashboard_fixture(root: Path) -> str:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    classification = classify_incident_failure(signal, linkage=linkage, attribution=attribution)
    impact = build_incident_impact(signal, classification=classification)
    plan = build_recovery_plan(
        signal,
        linkage=linkage,
        classification=classification,
        impact=impact,
        attribution=attribution,
    )
    verification = verify_recovery(
        signal,
        plan=plan,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )
    followups = generate_followups(
        signal,
        classification=classification,
        recovery_plan=plan,
        recovery_verification=verification,
        attribution=attribution,
    )
    policy = build_policy_update_plan(
        signal,
        classification=classification,
        followups=followups,
        recovery_verification=verification,
    )
    timeline = build_timeline(signal, linked_release=linkage)
    graph = build_causal_graph(
        signal,
        linkage=linkage,
        timeline=timeline,
    )
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_attribution(root, attribution)
    save_failure_classification(root, classification)
    save_impact(root, impact)
    save_recovery_plan(root, plan)
    save_recovery_verification(root, verification)
    save_followups(root, followups)
    save_policy_update_plan(root, policy)
    save_incident_timeline(root, timeline)
    save_causal_graph(root, graph)
    save_postmortem(root, signal.incident_id, "# Postmortem\n\nPublic-safe dashboard text.")
    save_incident_proof(root, build_incident_proof(root))
    return signal.incident_id


def test_incident_dashboard_routes_work(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    incident_id = _save_dashboard_fixture(root)
    client = TestClient(create_dashboard(root))

    paths = [
        "/app/incidents",
        "/app/incidents/list",
        f"/app/incidents/{incident_id}",
        "/app/incidents/latest",
        f"/app/incidents/{incident_id}/timeline",
        f"/app/incidents/{incident_id}/causal-graph",
        f"/app/incidents/{incident_id}/attribution",
        f"/app/incidents/{incident_id}/recovery",
        f"/app/incidents/{incident_id}/postmortem",
        f"/app/incidents/{incident_id}/followups",
        f"/app/incidents/{incident_id}/proof",
        "/app/incidents/metrics",
        "/app/incidents/readiness",
    ]

    for path in paths:
        response = client.get(path)
        assert response.status_code == 200, path


def test_incident_dashboard_content_is_public_safe(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    incident_id = _save_dashboard_fixture(root)
    client = TestClient(create_dashboard(root))

    detail = client.get(f"/app/incidents/{incident_id}").text.lower()
    timeline = client.get(f"/app/incidents/{incident_id}/timeline").text
    graph = client.get(f"/app/incidents/{incident_id}/causal-graph").text

    assert "payment_failure_rate" in detail
    assert "Incident timeline" in timeline
    assert "Incident causal graph" in graph
    for forbidden in ("fixture://", "raw logs", "stack trace", "secret=", "customer email"):
        assert forbidden not in detail
