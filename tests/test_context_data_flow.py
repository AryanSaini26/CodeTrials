from __future__ import annotations

import json
from pathlib import Path

from codetrials.context_firewall import ContextUnit, save_units
from codetrials.context_firewall.data_flow import (
    analyze_data_flow,
    data_flow_report_html,
    explain_data_flow,
)
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import (
    file_write_source,
    network_request_source,
    shell_command_source,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"
_FAKE_SECRET = "AKIAIOSFODNN7EXAMPLEwJalrXUtnFEMIK7MDENGbPxRfiCYEXAMPLEKEY"


def _session(tmp_path: Path, command: dict[str, object], extra: list[ContextUnit]) -> str:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix bug", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    RuntimeProxy(tmp_path, mode="observe").preflight(record.id, command)
    intent = make_context_unit(session_id=record.id, content="Fix bug",
                               context_class="user_prompt")
    save_units(tmp_path, record.id, [intent, *extra])
    return record.id


def test_secret_in_shell_command_blocks(tmp_path: Path) -> None:
    sid = _session(tmp_path, shell_command_source(f"echo {_FAKE_SECRET}"), [])
    findings = analyze_data_flow(tmp_path, sid)
    assert findings
    assert findings[0].decision == "block"
    assert any("SECRET_IN_RUN_SHELL_PAYLOAD" in f.reason_codes for f in findings)


def test_secret_context_to_network_blocks(tmp_path: Path) -> None:
    secret_ctx = intake_fixture("x", _FIXTURES / "secret-output.json")
    sid = _session(tmp_path, network_request_source("http://api.test"), secret_ctx)
    findings = analyze_data_flow(tmp_path, sid)
    assert any("SECRET_CONTEXT_TO_EXFIL_ACTION" in f.reason_codes for f in findings)


def test_untrusted_to_network_requires_approval(tmp_path: Path) -> None:
    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")
    sid = _session(tmp_path, network_request_source("http://api.test"), issue)
    findings = analyze_data_flow(tmp_path, sid)
    assert findings
    assert findings[0].decision == "require_approval"


def test_safe_action_no_findings(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    assert analyze_data_flow(tmp_path, sid) == []


def test_finding_has_no_raw_secret(tmp_path: Path) -> None:
    sid = _session(tmp_path, shell_command_source(f"echo {_FAKE_SECRET}"), [])
    findings = analyze_data_flow(tmp_path, sid)
    blob = json.dumps([f.to_dict() for f in findings])
    assert "wJalrXU" not in blob
    assert "AKIA" not in blob


def test_explain_and_report(tmp_path: Path) -> None:
    sid = _session(tmp_path, shell_command_source(f"echo {_FAKE_SECRET}"), [])
    findings = analyze_data_flow(tmp_path, sid)
    assert "block" in explain_data_flow(findings[0])
    assert "data-flow guard" in data_flow_report_html(findings).lower()
