# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

import sys
from pathlib import Path
from typing import cast

import pytest

from codetrials.intelligence import seed_advisories
from codetrials.intelligence.advisories import advisory_to_dict_list
from codetrials.intelligence.packs import build_packs

_SDK_PATH = Path(__file__).resolve().parents[1] / "sdk" / "python"
if str(_SDK_PATH) not in sys.path:
    sys.path.insert(0, str(_SDK_PATH))

from codetrials_intelligence import IntelligenceClient  # noqa: E402


def _valid_payload() -> dict[str, object]:
    return {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": "c1", "created_at": "2026-07-01T00:00:00+00:00",
        "codetrials_version": "1.0.0", "source_type": "pr_evaluation",
        "language_category": "python", "task_category": "bugfix",
        "agent_category": "claude", "agent_vendor_category": "anthropic",
        "policy_decision": "block", "finding_categories": ["ci_weakening"],
        "risk_score_bucket": "high", "trust_score_bucket": "41-60",
        "runtime_action_categories": ["write_file"], "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass", "hidden_tests": "fail",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
    }


# --- Dashboard ------------------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        "/intelligence", "/intelligence/advisories", "/intelligence/fingerprints",
        "/intelligence/packs", "/intelligence/drift", "/intelligence/updates",
        "/intelligence/contributions", "/intelligence/privacy", "/intelligence/simulation",
    ],
)
def test_intelligence_dashboard_pages(tmp_path: Path, path: str) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    client = TestClient(create_dashboard(tmp_path))
    response = client.get(path)
    assert response.status_code == 200


def test_dashboard_advisories_lists_seed(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    client = TestClient(create_dashboard(tmp_path))
    response = client.get("/intelligence/advisories")
    assert "CTA-2026-001" in response.text
    assert "verified" in response.text


def test_dashboard_privacy_page(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    client = TestClient(create_dashboard(tmp_path))
    response = client.get("/intelligence/privacy")
    assert "never collects source code" in response.text.lower()


# --- API ------------------------------------------------------------------

def test_api_read_endpoints(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.intelligence.api import create_intelligence_api

    client = TestClient(create_intelligence_api(tmp_path / "api.db", repo_root=tmp_path))
    advisories = cast("list[dict[str, object]]",
                      client.get("/api/intelligence/v1/advisories").json())
    assert any(a["id"] == "CTA-2026-001" for a in advisories)
    one = cast("dict[str, object]",
               client.get("/api/intelligence/v1/advisories/CTA-2026-001").json())
    assert one["id"] == "CTA-2026-001"
    assert client.get("/api/intelligence/v1/advisories/nope").status_code == 404

    packs = cast("list[dict[str, object]]",
                 client.get("/api/intelligence/v1/packs").json())
    assert any(p["pack_id"] == "agent-ci-weakening-2026-07" for p in packs)
    pack = client.get("/api/intelligence/v1/packs/agent-ci-weakening-2026-07").json()
    assert "policy.yaml" in pack["contents"]

    assert client.get("/api/intelligence/v1/drift").status_code == 200


def test_api_simulate(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.intelligence.api import create_intelligence_api

    client = TestClient(create_intelligence_api(tmp_path / "api.db", repo_root=tmp_path))
    response = client.post("/api/intelligence/v1/simulate",
                           json={"pack_id": "agent-ci-weakening-2026-07", "window": "90d"})
    assert response.status_code == 200
    assert "would_block" in response.json()
    assert client.post("/api/intelligence/v1/simulate",
                       json={"pack_id": "ghost"}).status_code == 404


def test_api_openapi_available(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.intelligence.api import create_intelligence_api

    client = TestClient(create_intelligence_api(tmp_path / "api.db"))
    assert client.get("/openapi.json").status_code == 200


# --- Python SDK -----------------------------------------------------------

def test_sdk_verifies_advisory_signature() -> None:
    client = IntelligenceClient(base_url="http://localhost:0")
    advisory = advisory_to_dict_list(seed_advisories())[0]
    assert client.verify_advisory(advisory) is True
    tampered = {**advisory, "severity": "low"}
    assert client.verify_advisory(tampered) is False


def test_sdk_verifies_pack_signature() -> None:
    client = IntelligenceClient(base_url="http://localhost:0")
    pack = build_packs(seed_advisories())[0].to_dict()
    assert client.verify_pack(pack) is True
    tampered = {**pack, "contents": {"policy.yaml": "rules: []\n"}}
    assert client.verify_pack(tampered) is False


def test_sdk_validate_privacy() -> None:
    client = IntelligenceClient(base_url="http://localhost:0")
    assert client.validate_privacy(_valid_payload()) == []
    bad = {**_valid_payload(), "file_path": "/etc/passwd"}
    assert client.validate_privacy(bad)


def test_sdk_submit_rejects_unsafe_locally() -> None:
    from codetrials_intelligence import IntelligenceError

    client = IntelligenceClient(base_url="http://localhost:0")
    bad = {**_valid_payload(), "diff": "secret leak"}
    with pytest.raises(IntelligenceError):
        client.submit_contribution(bad)
