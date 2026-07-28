from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.twin.config import PROFILES
from codetrials.twin.ir.expressions import Expression
from codetrials.twin.ir.schema import (
    Assignment,
    OperationalTwinIR,
    TransitionIR,
    validate_ir,
)
from codetrials.twin.ir.serialization import parse_ir, serialize_ir
from codetrials.twin.ir.types import DomainType, TypeDeclaration
from codetrials.twin.privacy import assert_public_artifact, check_public_tree
from codetrials.twin.reasons import all_reason_codes
from codetrials.twin.storage import DIRECTORIES, TwinWorkspace


def test_workspace_lifecycle_profiles_atomic_config_and_cleanup(tmp_path: Path) -> None:
    workspace = TwinWorkspace(tmp_path)
    status = workspace.init("explicit-state")
    assert status["initialized"] is True
    assert set(cast("list[str]", status["directories_present"])) == set(DIRECTORIES)
    config = json.loads((workspace.root / "config/twin.json").read_text())
    assert config["profile"] == "explicit-state"
    assert config["external_mutations_enabled"] is False
    assert config["generated_artifacts_require_review"] is True
    assert all(check["status"] == "ok" for check in workspace.doctor())
    assert "production-disabled-by-default" in PROFILES
    marker = workspace.root / "private/marker"
    marker.write_text("private", encoding="utf-8")
    assert workspace.clean()["decision"] == "skipped"
    assert marker.exists()
    assert workspace.clean(dry_run=True)["decision"] == "dry_run"
    assert workspace.clean(confirm=True)["decision"] == "cleaned"
    assert not marker.exists()


def test_workspace_paths_symlinks_and_privacy_fail_closed(tmp_path: Path) -> None:
    workspace = TwinWorkspace(tmp_path)
    workspace.init()
    with pytest.raises(ValueError, match="escapes"):
        workspace.safe_child("../../outside")
    with pytest.raises(ValueError, match="inside"):
        workspace.resolve_output(tmp_path / "outside")
    with pytest.raises(ValueError, match="private fields"):
        assert_public_artifact({"raw_http_body": "hidden"}, source="test")
    (workspace.root / "reports/link").symlink_to(tmp_path)
    assert check_public_tree(workspace.root).status == "failed"
    (workspace.root / "latest").rmdir()
    (workspace.root / "latest").symlink_to(tmp_path)
    with pytest.raises(ValueError, match="symlink"):
        workspace.clean(confirm=True)


def test_type_system_rejects_unbounded_domains_and_expression_arity() -> None:
    with pytest.raises(ValueError, match="minimum and maximum"):
        TypeDeclaration(name="attempt", domain_type=DomainType.BOUNDED_INTEGER)
    with pytest.raises(ValueError, match="max_items"):
        TypeDeclaration(name="queue", domain_type=DomainType.BOUNDED_SEQUENCE)
    with pytest.raises(ValueError, match="requires 2 operands"):
        Expression(operator="eq", operands=("$status",))
    declaration = TypeDeclaration(
        name="status",
        domain_type=DomainType.STATUS,
        enum_values=("ready", "deployed"),
    )
    assert declaration.unknown_allowed is True


def test_ir_is_deterministic_and_validates_references() -> None:
    model = OperationalTwinIR(
        model_id="model-" + "a" * 16,
        model_version=1,
        workflow_category="software_release",
        type_declarations=(
            TypeDeclaration(
                name="status",
                domain_type=DomainType.STATUS,
                enum_values=("ready", "deployed"),
            ),
        ),
        transitions=(
            TransitionIR(
                transition_id="deploy",
                category="deployment",
                guard=Expression(operator="eq", operands=("$status", "ready")),
                effects=(Assignment(variable="status", value="deployed"),),
            ),
        ),
        limitations=("fixture_only",),
    )
    assert validate_ir(model) == ()
    text = serialize_ir(model)
    assert parse_ir(text) == model
    assert model.digest() == parse_ir(text).digest()
    invalid = model.model_copy(
        update={
            "transitions": (
                model.transitions[0].model_copy(
                    update={"effects": (Assignment(variable="missing", value=True),)}
                ),
            )
        }
    )
    assert "deploy:unknown_effect_variable" in validate_ir(invalid)


def test_reason_registry_and_cli_surface() -> None:
    codes = all_reason_codes()
    assert "TWIN_DOMAIN_UNBOUNDED" in codes
    assert "TWIN_GENERATED_MODEL_NOT_REVIEWED" in codes
    assert len(codes) == len(set(codes))
    result = CliRunner().invoke(app, ["twin", "--help"])
    assert result.exit_code == 0
    for command in ("init", "status", "doctor", "reasons", "privacy-check", "boundaries", "clean"):
        assert command in result.stdout
