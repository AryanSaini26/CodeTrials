# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the Release Assurance dashboard routes (Phase 25)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.release_assurance.attestation import build_release_attestation
from codetrials.release_assurance.store import init_layout, save_latest, save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "ai-pr-payment-change.json"


def _setup(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    payload = json.loads(_FIX.read_text(encoding="utf-8"))
    from codetrials.release_assurance.collect import collect_from_payload, pr_header
    from codetrials.release_assurance.model import build_candidate

    context = collect_from_payload(payload)
    candidate = build_candidate(pr_header(payload), context.context_hash, "repo")
    gate = {"decision": "release_allowed_with_monitoring", "reason_codes": []}
    save_latest(tmp_path, "release-candidate.json", candidate.to_dict())
    save_latest(tmp_path, "collected-evidence.json", context.to_dict())
    save_latest(tmp_path, "risk-profile.json", {"overall_risk": "high"})
    save_latest(tmp_path, "gate-result.json", gate)
    save_record(tmp_path, "releases", candidate.release_candidate_id, candidate.to_dict())
    attestation = build_release_attestation(
        candidate=candidate.to_dict(), evidence=context.to_dict(),
        risk_profile={"overall_risk": "high"}, blast_radius=None, plan=None,
        gate_result=gate, monitor_pack=None, outcome=None, rollback_plan=None)
    save_latest(tmp_path, "release-attestation.json", attestation.to_dict())
    return tmp_path


def test_index_and_pages(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    for page in ("release-assurance", "release-assurance/candidates", "release-assurance/risk",
                 "release-assurance/blast-radius", "release-assurance/plans",
                 "release-assurance/gates", "release-assurance/monitor-packs",
                 "release-assurance/outcomes", "release-assurance/rollbacks",
                 "release-assurance/attestations", "release-assurance/compliance",
                 "release-assurance/metrics", "release-assurance/readiness"):
        assert client.get(f"/app/{page}").status_code == 200, page
        assert client.get(f"/{page}").status_code == 200, page


def test_attestation_verification_shown(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    text = client.get("/app/release-assurance/attestations").text
    assert "Verified: <strong>True</strong>" in text


def test_pages_have_no_forbidden_data(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    for page in ("release-assurance/candidates", "release-assurance/risk"):
        text = client.get(f"/app/{page}").text
        assert "/users/" not in text
        assert "pr_body" not in text
