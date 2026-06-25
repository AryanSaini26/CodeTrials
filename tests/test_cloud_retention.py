# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials_cloud import create_cloud_app
from codetrials_cloud.db import connect
from codetrials_cloud.retention import (
    count_org,
    delete_org,
    delete_report,
    export_org,
    export_report,
)

_REPORT = {
    "visibility": "private",
    "suite_run_id": "s1",
    "summary": {"suite_name": "Demo", "agents": []},
}


def _setup(tmp_path: Path) -> tuple[Path, str, str]:
    db = tmp_path / "cloud.db"
    client = TestClient(create_cloud_app(db))
    org = client.post("/api/v1/orgs", json={"name": "Acme"}).json()
    token = org["token"]
    report = client.post(
        "/api/v1/reports", json=_REPORT, headers={"Authorization": f"Bearer {token}"}
    ).json()
    return db, org["id"], report["id"]


def test_export_and_delete_report(tmp_path: Path) -> None:
    db, _org_id, report_id = _setup(tmp_path)
    with connect(db) as conn:
        record = export_report(conn, report_id)
        assert record is not None
        assert "summary_json" in record
        result = delete_report(conn, report_id)
        assert result.reports == 1
        assert export_report(conn, report_id) is None


def test_count_and_delete_org(tmp_path: Path) -> None:
    db, org_id, _report_id = _setup(tmp_path)
    with connect(db) as conn:
        planned = count_org(conn, org_id)
        assert planned.orgs == 1
        assert planned.reports == 1
        exported = export_org(conn, org_id)
        assert exported["org"] is not None
        deleted = delete_org(conn, org_id)
        assert deleted.orgs == 1
        assert count_org(conn, org_id).orgs == 0
        assert count_org(conn, org_id).reports == 0
