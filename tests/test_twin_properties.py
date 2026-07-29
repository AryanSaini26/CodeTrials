from __future__ import annotations

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.twin.ir.expressions import Expression
from codetrials.twin.properties.compiler import compile_properties
from codetrials.twin.properties.review import approve_artifact
from codetrials.twin.properties.schema import PropertyCategory, PropertySpecification
from codetrials.twin.properties.templates import install_profile
from codetrials.twin.properties.validation import validate_property_bundle


def test_safe_release_profile_covers_required_property_families() -> None:
    bundle = install_profile("safe-software-release")
    categories = {item.category for item in bundle.properties}
    assert {
        PropertyCategory.SAFETY,
        PropertyCategory.BOUNDED_LIVENESS,
        PropertyCategory.ORDERING,
        PropertyCategory.AUTHORIZATION,
        PropertyCategory.SEGREGATION_OF_DUTIES,
        PropertyCategory.DATA_FLOW,
        PropertyCategory.HUMAN_APPROVAL,
    } <= categories
    assert validate_property_bundle(bundle) == ()
    compiled = compile_properties(bundle)
    assert len(compiled) == len(bundle.properties)
    assert all(item.bound is not None for item in compiled if item.category == "bounded_liveness")


def test_temporal_properties_require_bounds_and_assumptions_exist() -> None:
    with pytest.raises(ValidationError, match="explicit bound"):
        PropertySpecification(
            property_id="property-missing-bound",
            category=PropertyCategory.BOUNDED_LIVENESS,
            applies_to="path",
            predicate=Expression(operator="eq", operands=("$done", True)),
        )
    bundle = install_profile("safe-software-release")
    invalid = bundle.model_copy(
        update={
            "properties": (
                bundle.properties[0].model_copy(
                    update={"assumption_ids": ("assumption-missing",)}
                ),
            )
        }
    )
    assert validate_property_bundle(invalid) == (
        "property-no-authority-expansion:missing_assumption",
    )


def test_review_records_bind_hash_version_reviewer_and_limitations() -> None:
    bundle = install_profile("safe-software-release")
    record = approve_artifact(
        artifact_type="property_bundle",
        artifact_hash=bundle.digest(),
        artifact_version=bundle.bundle_version,
        reviewer_category="formal_methods_reviewer",
        approved_at="2026-07-28T10:00:00Z",
        limitations=("fixture_only",),
    )
    assert record.decision == "approved"
    assert len(record.approval_hash) == 64
    changed = approve_artifact(
        artifact_type="property_bundle",
        artifact_hash="0" * 64,
        artifact_version=1,
        reviewer_category="formal_methods_reviewer",
        approved_at="2026-07-28T10:00:00Z",
        limitations=("fixture_only",),
    )
    assert changed.approval_hash != record.approval_hash


def test_property_cli_surface() -> None:
    result = CliRunner().invoke(app, ["twin", "property", "--help"])
    assert result.exit_code == 0
    assert "install" in result.stdout
    assert "review" in result.stdout
