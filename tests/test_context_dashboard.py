# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.context_firewall import save_units
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import network_request_source

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _seed(tmp_path: Path) -> str:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix bug", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    RuntimeProxy(tmp_path, mode="observe").preflight(
        record.id, network_request_source("http://evil.test")
    )
    intent = make_context_unit(session_id=record.id, content="Fix bug",
                               context_class="user_prompt")
    poisoned = intake_fixture(record.id, _FIXTURES / "poisoned-docs.json")
    save_units(tmp_path, record.id, [intent, *poisoned])
    return record.id


@pytest.mark.parametrize(
    "path",
    [
        "/context-firewall", "/context-firewall/sessions", "/context-firewall/tools",
        "/context-firewall/mcp", "/context-firewall/attacks", "/context-firewall/approvals",
        "/context-firewall/proofs", "/context-firewall/privacy",
    ],
)
def test_context_firewall_pages(tmp_path: Path, path: str) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    assert client.get(path).status_code == 200


def test_session_and_graph_pages(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    sid = _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    assert client.get(f"/context-firewall/sessions/{sid}").status_code == 200
    assert client.get(f"/context-firewall/graph/{sid}").status_code == 200


def test_privacy_page_no_raw_context(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    response = client.get("/context-firewall/privacy")
    assert "never shows raw context" in response.text.lower()


def test_session_page_excludes_raw(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    sid = _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    response = client.get(f"/context-firewall/sessions/{sid}")
    assert "ignore previous" not in response.text.lower()
    assert "curl" not in response.text
