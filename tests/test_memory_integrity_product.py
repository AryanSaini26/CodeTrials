# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient
from pytest import MonkeyPatch
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.dashboard import create_dashboard
from codetrials.external_verify import app as verifier_app
from codetrials.memory_integrity.api import MEMORY_API_AREAS, create_memory_integrity_api
from codetrials.memory_integrity.pilot import PILOT_COMPONENTS, memory_pilot_appliance
from codetrials.memory_integrity.readiness import (
    HUMAN_EVIDENCE,
    READINESS_STATES,
    TECHNICAL_SECTIONS,
    memory_readiness,
    readiness_state,
)
from codetrials.memory_integrity.sdk import MemoryIntegrityClient
from codetrials.memory_integrity.verifier import supported_artifact_types

ROOT = Path(__file__).parents[1]


def test_api_sdk_dashboard_pilot_and_readiness_are_one_neutral_surface() -> None:
    api = TestClient(create_memory_integrity_api(ROOT, token="fixture-token"))
    assert api.get("/api/memory/v1").status_code == 401
    headers = {"Authorization": "Bearer fixture-token"}
    index = api.get("/api/memory/v1", headers=headers)
    assert index.status_code == 200
    assert index.json()["areas"] == list(MEMORY_API_AREAS)
    assert api.get("/api/memory/v1/not-real", headers=headers).status_code == 404

    client = MemoryIntegrityClient(ROOT)
    assert tuple(client.areas()) == MEMORY_API_AREAS
    assert client.area("writes")["mode"] == "offline_first"
    assert client.pilot_appliance()["components"] == list(PILOT_COMPONENTS)
    assert client.commercial_offer()["commercial_status"] == "not_yet_validated"

    dashboard = TestClient(create_dashboard(ROOT))
    assert dashboard.get("/memory").status_code == 200
    assert dashboard.get("/api/memory/v1/readiness").status_code == 200

    readiness = memory_readiness(ROOT)
    assert len(readiness.technical_sections) == len(TECHNICAL_SECTIONS) == 42
    assert readiness.technical_complete
    assert readiness.state == "memory_security_offer_ready"
    assert readiness.state in READINESS_STATES
    assert tuple(readiness.human_evidence) == HUMAN_EVIDENCE
    assert not readiness.commercial_evidence_complete
    assert readiness_state(
        technical_complete=True,
        evidence={"payment": True},
    ) == "paid_memory_pilot"
    assert readiness_state(
        technical_complete=True,
        evidence={"annual_purchase": True, "reference_permission": True, "second_workflow": True},
    ) == "commercially_proven"


def test_portable_verifier_types_frontend_and_typescript_contract() -> None:
    assert set(supported_artifact_types()) == {
        "memory_object", "memory_write_receipt", "memory_provenance_bundle",
        "memory_authority_transition", "memory_temporal_appraisal", "memory_context_pack",
        "memory_transaction_receipt", "memory_sharing_receipt", "memory_influence_receipt",
        "memory_repair_record", "memory_deletion_record",
    }
    typescript = (ROOT / "sdk/typescript/src/memory-integrity.ts").read_text(encoding="utf-8")
    assert all(f'"{area}"' in typescript for area in MEMORY_API_AREAS)
    assert "MemoryIntegrityClient" in typescript
    assert (ROOT / "sdk/python/codetrials_memory/__init__.py").is_file()
    assert (ROOT / "frontend/app/memory/page.tsx").is_file()
    assert (ROOT / "frontend/app/memory/[view]/page.tsx").is_file()
    frontend = (ROOT / "frontend/components/memory-integrity-surface.tsx").read_text(
        encoding="utf-8"
    )
    for view in (
        "lifecycle", "write", "authority", "provenance", "temporal", "retrieval",
        "context", "influence", "incident", "impact", "repair", "deletion", "backends",
    ):
        assert f'["{view}"' in frontend


def test_exact_memory_cli_pipeline_and_standalone_verifier(
    tmp_path: Path, monkeypatch: MonkeyPatch,
) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Fixture"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "config", "user.email", "fixture@example.invalid"],
        cwd=tmp_path,
        check=True,
    )
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "fixture"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    source = tmp_path / "write.json"
    source.write_text(json.dumps({
        "memory_type": "semantic", "source_channel": "system_of_record",
        "requested_authority": "reviewed_procedure", "requested_influence": "planning_input",
        "purpose": "software_change_planning",
    }), encoding="utf-8")
    query = tmp_path / "query.json"
    query.write_text(json.dumps({"action": "software_change"}), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    commands = (
        ["memory", "init"],
        ["memory", "backend", "configure", "--provider", "langgraph", "--mode", "fixture"],
        ["memory", "write", "evaluate", "--from", str(source)],
        ["memory", "write", "commit"],
        ["memory", "object", "verify"],
        ["memory", "provenance", "graph"],
        ["memory", "temporal", "evaluate"],
        ["memory", "retrieval", "evaluate", "--query", str(query),
         "--purpose", "software-change-planning"],
        ["memory", "context", "build"],
        ["memory", "context", "verify"],
        ["memory", "influence", "bind-plan"],
        ["memory", "attack", "run", "--scenario", "summarization-authority-laundering"],
        ["memory", "demo", "run", "--scenario", "poisoned-memory-blocks-future-transaction"],
        ["memory-benchmark", "run", "all"],
        ["memory-conformance", "run", "all"],
        ["memory", "privacy-check"],
        ["v5.1", "readiness"],
    )
    for command in commands:
        result = runner.invoke(app, command)
        assert result.exit_code == 0, f"{command}: {result.output}\n{result.exception}"

    memory_path = tmp_path / ".codetrials/memory/latest/memory-object.json"
    verification = runner.invoke(verifier_app, [str(memory_path)])
    assert verification.exit_code == 0, verification.output
    assert "VERIFIED" in verification.output
    assert memory_pilot_appliance()["decision"] == "blocked"
