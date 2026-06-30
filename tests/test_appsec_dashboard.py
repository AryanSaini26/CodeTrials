# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Tests for the AppSec twin dashboard routes (Phase 27)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.compose import compose_twin
from codetrials.appsec_twin.data import infer_data_model
from codetrials.appsec_twin.discover import discover_surface
from codetrials.appsec_twin.store import init_layout, save_latest
from codetrials.dashboard.app import create_dashboard
from codetrials.validation.campaign import generate_by_category
from codetrials.validation.runner import run_campaign
from codetrials.validation.store import init_layout as val_init
from codetrials.validation.store import save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _setup(tmp_path: Path) -> tuple[Path, str]:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "surface.json", discover_surface(_FIX / "fastapi-app").to_dict())
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    save_latest(tmp_path, "data-model.json", infer_data_model(_FIX / "fastapi-app").to_dict())
    compose_twin(tmp_path)
    val_init(tmp_path)
    campaign = generate_by_category("twin_x", "idor")
    save_record(tmp_path, "campaigns", campaign.campaign_id, campaign.to_dict())
    result = run_campaign(tmp_path, campaign)
    save_record(tmp_path, "runs", result.run_id, result.to_dict())
    return tmp_path, result.run_id


def test_index_and_model_routes(tmp_path: Path) -> None:
    repo, _ = _setup(tmp_path)
    client = TestClient(create_dashboard(repo))
    for page in ("appsec-twin", "appsec-twin/surface", "appsec-twin/routes", "appsec-twin/auth",
                 "appsec-twin/data", "appsec-twin/campaigns", "appsec-twin/runs",
                 "appsec-twin/proofs", "appsec-twin/regression-packs", "appsec-twin/metrics",
                 "appsec-twin/readiness"):
        assert client.get(f"/app/{page}").status_code == 200, page
        assert client.get(f"/{page}").status_code == 200, page


def test_exploit_graph_route(tmp_path: Path) -> None:
    repo, run_id = _setup(tmp_path)
    client = TestClient(create_dashboard(repo))
    assert client.get(f"/app/appsec-twin/exploit-graphs/{run_id}").status_code == 200


def test_pages_have_no_raw_paths(tmp_path: Path) -> None:
    repo, _ = _setup(tmp_path)
    client = TestClient(create_dashboard(repo))
    for page in ("appsec-twin/surface", "appsec-twin/routes", "appsec-twin/auth"):
        text = client.get(f"/app/{page}").text
        assert "/users/" not in text
        assert "/admin/" not in text
