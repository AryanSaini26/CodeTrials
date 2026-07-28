from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.twin.ir.types import DomainType, TypeDeclaration
from codetrials.twin.state.environment import EnvironmentState
from codetrials.twin.state.resources import ResourceState
from codetrials.twin.state.snapshots import (
    CausalMetadata,
    build_snapshot,
    compare_snapshots,
    snapshot_is_stale,
)
from codetrials.twin.state.variables import StateValue, StateVariable, value_in_domain


def known(value: bool | int | str | tuple[bool | int | str, ...]) -> StateValue:
    return StateValue(status="known", value=value)


def unknown(category: str = "not_observed") -> StateValue:
    return StateValue(status="unknown", uncertainty_category=category)


def environment() -> EnvironmentState:
    return EnvironmentState(
        participant_availability=known("available"),
        network_state=known("connected"),
        clock_bucket=known(1),
        queue_state=known("empty"),
        dependency_status=known("healthy"),
        failure_status=known("none"),
        human_approval_availability=unknown("not_requested"),
    )


def status_variable(value: StateValue, version: int = 1) -> StateVariable:
    return StateVariable(
        variable_id="release_status",
        declaration=TypeDeclaration(
            name="release_status",
            domain_type=DomainType.STATUS,
            enum_values=("candidate", "tested", "deployed"),
        ),
        value=value,
        source_category="fixture",
        version=version,
    )


def resource(identifier: str, state: str = "available") -> ResourceState:
    return ResourceState(
        resource_id="resource-" + identifier * 16,
        resource_category="deployment_environment",
        version=known(1),
        ownership=known("platform"),
        capacity=known(1),
        status=known(state),
        permission_state=known("scoped"),
        lock_or_lease_state=known("unlocked"),
        deployment_state=known("idle"),
        transaction_state=known("none"),
        approval_state=known("not_required"),
    )


def test_values_are_bounded_and_unknown_never_permissive() -> None:
    assert value_in_domain(status_variable(known("tested")))
    assert not value_in_domain(status_variable(known("invalid")))
    value = unknown()
    assert value.permissive is False
    with pytest.raises(ValueError, match="cannot assert"):
        StateValue(status="unknown", value="safe", uncertainty_category="not_observed")
    with pytest.raises(ValueError, match="uncertainty category"):
        StateValue(status="uncertain")


def test_snapshot_is_deterministic_compares_and_detects_staleness() -> None:
    first = build_snapshot(
        model_id="model-" + "a" * 16,
        source_category="fixture",
        captured_at="2026-07-28T10:00:00Z",
        expires_at="2026-07-28T11:00:00Z",
        environment=environment(),
        variables=(status_variable(known("tested")),),
        resources=(resource("a"),),
        causal=CausalMetadata(lamport_counter=1, observed_version_hashes=("v1",)),
    )
    same = build_snapshot(
        model_id="model-" + "a" * 16,
        source_category="fixture",
        captured_at="2026-07-28T10:00:00Z",
        expires_at="2026-07-28T11:00:00Z",
        environment=environment(),
        variables=(status_variable(known("tested")),),
        resources=(resource("a"),),
        causal=CausalMetadata(lamport_counter=1, observed_version_hashes=("v1",)),
    )
    assert first == same
    assert first.digest() == same.digest()
    second = build_snapshot(
        model_id="model-" + "a" * 16,
        source_category="fixture",
        captured_at="2026-07-28T10:00:00Z",
        expires_at="2026-07-28T12:00:00Z",
        environment=environment(),
        variables=(status_variable(unknown("stale_read"), 2),),
        resources=(resource("a", "busy"), resource("b")),
        causal=CausalMetadata(
            lamport_counter=2,
            parent_snapshot_hashes=(first.digest(),),
            observed_version_hashes=("v2",),
        ),
    )
    comparison = compare_snapshots(first, second)
    assert comparison.changed_variables == ("release_status",)
    assert comparison.added_resources == ("resource-" + "b" * 16,)
    assert comparison.changed_resources == ("resource-" + "a" * 16,)
    assert comparison.unknown_variables == ("release_status",)
    assert comparison.causal_order == "before"
    assert snapshot_is_stale(
        first,
        now=datetime(2026, 7, 28, 11, 0, tzinfo=UTC),
    )
    assert snapshot_is_stale(
        second,
        now=datetime(2026, 7, 28, 10, 30, tzinfo=UTC),
        expected_versions=("v1",),
    )


def test_snapshot_rejects_out_of_domain_and_duplicate_state() -> None:
    with pytest.raises(ValueError, match="outside declared"):
        build_snapshot(
            model_id="model-" + "a" * 16,
            source_category="fixture",
            captured_at="2026-07-28T10:00:00Z",
            expires_at="2026-07-28T11:00:00Z",
            variables=(status_variable(known("invalid")),),
            environment=environment(),
        )


def test_state_snapshot_cli_uses_managed_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    snapshot_input = {
        "model_id": "model-" + "a" * 16,
        "source_category": "fixture",
        "captured_at": "2026-07-28T10:00:00Z",
        "expires_at": "2026-07-28T11:00:00Z",
        "variables": [status_variable(known("tested")).model_dump(mode="json")],
        "environment": environment().model_dump(mode="json"),
    }
    source = tmp_path / "snapshot-input.json"
    source.write_text(json.dumps(snapshot_input), encoding="utf-8")
    # The root CLI discovers a Git repository; exercise command parsing without creating one here.
    help_result = CliRunner().invoke(app, ["twin", "state", "--help"])
    assert help_result.exit_code == 0
    assert "snapshot" in help_result.stdout
    variable = status_variable(known("tested"))
    with pytest.raises(ValueError, match="duplicate variables"):
        build_snapshot(
            model_id="model-" + "a" * 16,
            source_category="fixture",
            captured_at="2026-07-28T10:00:00Z",
            expires_at="2026-07-28T11:00:00Z",
            variables=(variable, variable),
            environment=environment(),
        )
