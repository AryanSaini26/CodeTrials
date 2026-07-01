# pyright: reportMissingParameterType=false, reportUnknownParameterType=false
# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportArgumentType=false, reportIndexIssue=false
"""Tests for the incident forensics SDKs (Phase 27)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from tests.git_helpers import create_repository

_SDK_PATH = Path(__file__).resolve().parents[1] / "sdk" / "python"
if str(_SDK_PATH) not in sys.path:
    sys.path.insert(0, str(_SDK_PATH))

from codetrials_incident import IncidentClient  # noqa: E402

INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


class _Backed(IncidentClient):
    def __init__(self, client: TestClient) -> None:
        super().__init__(base_url="http://testserver")
        self._client = client

    def _get(self, path: str) -> object:  # type: ignore[override]
        return self._client.get(path).json()

    def _post(
        self,
        path: str,
        payload: dict[str, object] | None = None,
    ) -> object:  # type: ignore[override]
        return self._client.post(path, json=payload or {}).json()


def _sdk(tmp_path: Path) -> _Backed:
    root = create_repository(tmp_path / "repo")
    return _Backed(TestClient(create_dashboard(root)))


def _incident_payload() -> dict[str, object]:
    return json.loads(
        (INCIDENTS / "payment-error-spike-after-ai-release.json").read_text(encoding="utf-8")
    )


def _release_payload() -> dict[str, object]:
    return json.loads(
        (RELEASES / "incident-matching-release.json").read_text(encoding="utf-8")
    )


def test_python_incident_sdk_flow(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    ingested = client.ingest_incident(_incident_payload())
    incident_id = str(ingested["incident"]["incident_id"])

    assert client.list_incidents()[0]["incident_id"] == incident_id
    assert "raw_private_ref" not in json.dumps(client.get_incident(incident_id))
    assert client.link_incident_to_release(incident_id, _release_payload())["status"] == "linked"
    assert client.build_incident_timeline(incident_id)["events"]
    assert client.build_causal_graph(incident_id)["nodes"]
    assert client.analyze_ai_change_attribution(incident_id)["classification"]
    assert client.generate_recovery_plan(incident_id)["recommended_option"]
    assert "postmortem" in client.generate_postmortem(incident_id)
    proof = client.get_incident_proof(incident_id)
    proof_id = str(proof["proof"]["proof_id"])
    assert client.verify_incident_proof(proof_id)["verified"] is True
    assert "incidents_ingested" in client.get_incident_metrics()


def test_typescript_incident_sdk_exists() -> None:
    ts = Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "incident.ts"
    assert ts.is_file()
    text = ts.read_text(encoding="utf-8")
    for method in (
        "ingestIncident",
        "listIncidents",
        "getIncident",
        "linkIncidentToRelease",
        "buildIncidentTimeline",
        "buildCausalGraph",
        "analyzeAIChangeAttribution",
        "generateRecoveryPlan",
        "generatePostmortem",
        "getIncidentProof",
        "verifyIncidentProof",
        "getIncidentMetrics",
    ):
        assert method in text
    index = ts.parent / "index.ts"
    assert "./incident.js" in index.read_text(encoding="utf-8")
