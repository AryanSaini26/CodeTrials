from __future__ import annotations

import json
from pathlib import Path

from codetrials.context_firewall import save_units
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.context_firewall.metrics import (
    compute_context_metrics,
    context_trace_chrome,
    context_trace_otlp,
    export_trace,
    metrics_markdown,
)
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


def test_metrics_computed(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_context_metrics(tmp_path)
    assert metrics.context_units_created >= 2
    assert metrics.poisoned_context_detected >= 1
    assert metrics.sensitive_actions_blocked >= 1
    assert "poisoned_context" in metrics.context_units_by_trust_level
    assert "Context Firewall metrics" in metrics_markdown(metrics)


def test_chrome_trace(tmp_path: Path) -> None:
    sid = _seed(tmp_path)
    trace = context_trace_chrome(tmp_path, sid)
    assert "traceEvents" in trace
    blob = json.dumps(trace)
    assert "evil.test" not in blob
    assert "ignore previous" not in blob.lower()


def test_otlp_trace(tmp_path: Path) -> None:
    sid = _seed(tmp_path)
    trace = context_trace_otlp(tmp_path, sid)
    assert "resourceSpans" in trace
    blob = json.dumps(trace)
    assert "curl" not in blob


def test_export_trace(tmp_path: Path) -> None:
    sid = _seed(tmp_path)
    otlp = export_trace(tmp_path, sid, tmp_path / "t.otlp.json", fmt="otlp-json")
    chrome = export_trace(tmp_path, sid, tmp_path / "t.json", fmt="chrome-trace")
    assert otlp.is_file()
    assert chrome.is_file()


def test_metrics_no_raw_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    blob = json.dumps(compute_context_metrics(tmp_path).to_dict())
    assert "evil.test" not in blob
    assert "ignore previous" not in blob.lower()
