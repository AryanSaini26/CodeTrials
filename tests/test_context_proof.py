from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from codetrials.context_firewall import ContextUnit, save_units
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.context_firewall.proof import (
    build_context_proof,
    context_proof_to_json,
    explain_context_proof,
    load_context_proof,
    save_context_proof,
    verify_context_proof,
)
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import file_write_source, network_request_source

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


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


def test_proof_generated_and_verifies(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    proof = build_context_proof(tmp_path, sid)
    assert verify_context_proof(proof) is True
    assert proof.decision == "allow"


def test_proof_blocks_poisoned(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    sid = _session(tmp_path, network_request_source("http://evil.test"), poisoned)
    proof = build_context_proof(tmp_path, sid)
    assert proof.decision == "block"
    assert any("POISONED" in rc for rc in proof.reason_codes)


def test_tampered_graph_hash_fails(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    proof = build_context_proof(tmp_path, sid)
    assert verify_context_proof(replace(proof, context_graph_hash="0" * 64)) is False


def test_tampered_decision_fails(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    sid = _session(tmp_path, network_request_source("http://evil.test"), poisoned)
    proof = build_context_proof(tmp_path, sid)
    assert verify_context_proof(replace(proof, decision="allow")) is False


def test_tampered_reason_code_fails(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    proof = build_context_proof(tmp_path, sid)
    assert verify_context_proof(replace(proof, reason_codes=("FAKE",))) is False


def test_proof_roundtrip(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    proof = build_context_proof(tmp_path, sid)
    path = tmp_path / "proof.json"
    path.write_text(context_proof_to_json(proof), encoding="utf-8")
    loaded = load_context_proof(path)
    assert verify_context_proof(loaded) is True
    save_context_proof(tmp_path, proof)


def test_proof_explanation(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    text = explain_context_proof(build_context_proof(tmp_path, sid))
    assert "Context proof" in text
    assert "verified" in text


def test_proof_has_no_raw_content(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    sid = _session(tmp_path, network_request_source("http://evil.test"), poisoned)
    proof = build_context_proof(tmp_path, sid)
    blob = json.dumps(proof.to_dict())
    assert "curl" not in blob
    assert "evil.test" not in blob
