# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit buyer persona library tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.personas import (
    PERSONA_ORDER,
    export_payload,
    get_persona,
    list_personas,
    resolve_persona_id,
    validate_persona_library,
    write_personas,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_persona_library_is_complete() -> None:
    personas = list_personas()

    assert [persona.id for persona in personas] == list(PERSONA_ORDER)
    assert validate_persona_library() == []
    for persona in personas:
        assert persona.pain_points
        assert persona.likely_objections
        assert persona.preferred_proof_artifacts
        assert persona.qualifying_questions
        assert persona.technical_concerns
        assert persona.privacy_concerns
        assert persona.preferred_demo_angle


def test_launch_persona_lookup_alias_and_unknown() -> None:
    assert get_persona("appsec").title == "Application Security"
    assert resolve_persona_id("dev-productivity") == "developer_productivity"
    assert resolve_persona_id("security_manager") == "security_engineering_manager"
    with pytest.raises(ValueError, match="unknown persona"):
        get_persona("finance")


def test_launch_persona_export_payload_and_file(tmp_path: Path) -> None:
    payload = export_payload()
    path = write_personas(tmp_path / "buyer-personas.json")
    loaded = json.loads(path.read_text(encoding="utf-8"))

    assert payload["schema_version"] == "3.0"
    assert payload["privacy_profile"] == "source_free"
    personas = cast("list[object]", payload["personas"])
    assert isinstance(personas, list)
    assert len(personas) == len(PERSONA_ORDER)
    assert loaded == payload


def test_launch_persona_cli_list_show_export(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    list_result = runner.invoke(app, ["launch", "personas", "list"])
    assert list_result.exit_code == 0, list_result.output
    assert "appsec" in list_result.output
    assert "ciso" in list_result.output

    show_result = runner.invoke(app, ["launch", "personas", "show", "appsec"])
    assert show_result.exit_code == 0, show_result.output
    assert "Application Security" in show_result.output
    assert "qualifying_questions" in show_result.output

    alias_result = runner.invoke(app, ["launch", "personas", "show", "dev-productivity"])
    assert alias_result.exit_code == 0, alias_result.output
    assert "developer_productivity" in alias_result.output

    unknown_result = runner.invoke(app, ["launch", "personas", "show", "unknown"])
    assert unknown_result.exit_code == 2
    assert "Unknown launch persona" in unknown_result.output

    export_result = runner.invoke(
        app,
        ["launch", "personas", "export", "--out", "buyer-personas.json"],
    )
    assert export_result.exit_code == 0, export_result.output
    exported = json.loads((root / "buyer-personas.json").read_text(encoding="utf-8"))
    assert len(exported["personas"]) == len(PERSONA_ORDER)
