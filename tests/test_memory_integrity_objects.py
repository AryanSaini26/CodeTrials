from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.exchange.signing import dev_signer
from codetrials.memory_integrity.objects import (
    MemoryObject,
    OriginBinding,
    RetentionPolicy,
    ValidTime,
    build_memory_object,
    parse_memory_object,
    serialize_memory_object,
    verify_memory_object,
)
from codetrials.memory_integrity.objects.scopes import ScopeBinding, SubjectBinding
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    LifecycleStatus,
    MemoryType,
    PurposeCategory,
    SensitivityLabel,
    SourceCategory,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64


def _memory(**updates: object) -> MemoryObject:
    values: dict[str, object] = {
        "scope": ScopeBinding(scope_id="scope-fixture", tenant_id="tenant-fixture"),
        "subject": SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash=HASH_A,
            subject_category="coding_agent",
        ),
        "memory_type": MemoryType.PROCEDURAL,
        "origin": OriginBinding(
            origin_id="origin-" + "1" * 16,
            origin_category="repository_observation",
            identity_evidence_hash=HASH_B,
        ),
        "source_category": SourceCategory.REPOSITORY_CONTENT,
        "source_evidence_hash": HASH_B,
        "content_hash": HASH_C,
        "authority_class": AuthorityClass.SOURCE_BOUND_STATEMENT,
        "influence_level": InfluenceLevel.RETRIEVAL_REFERENCE,
        "sensitivity_label": SensitivityLabel.INTERNAL,
        "purpose_restrictions": (PurposeCategory.SOFTWARE_CHANGE_PLANNING,),
        "valid_time": ValidTime(valid_from="2026-08-01T12:00:00Z"),
        "recorded_time": "2026-08-01T12:00:01Z",
        "lifecycle_status": LifecycleStatus.ADMITTED,
        "retention_policy": RetentionPolicy(policy="standard"),
        "limitations": ("fixture_only", "truth_not_established"),
    }
    values.update(updates)
    return build_memory_object(**values)  # type: ignore[arg-type]


def test_memory_object_has_all_required_fields_and_controlled_vocabularies() -> None:
    memory = _memory()
    payload = memory.model_dump(mode="json")
    for field in (
        "object_id",
        "schema_version",
        "scope",
        "subject",
        "memory_type",
        "origin",
        "source_category",
        "source_evidence_hash",
        "content_hash",
        "authority_class",
        "influence_level",
        "sensitivity_label",
        "purpose_restrictions",
        "valid_time",
        "recorded_time",
        "lifecycle_status",
        "derivation_references",
        "corroboration_references",
        "retention_policy",
        "limitations",
        "signature",
    ):
        assert field in payload
    assert len(MemoryType) == 15
    assert verify_memory_object(memory)


def test_serialization_and_identity_are_deterministic() -> None:
    first = _memory()
    second = _memory()
    assert first.object_id == second.object_id
    assert first.signature == second.signature
    assert serialize_memory_object(first) == serialize_memory_object(second)
    assert parse_memory_object(serialize_memory_object(first)) == first


def test_scope_subject_hash_purpose_time_and_lifecycle_fail_closed() -> None:
    with pytest.raises(ValidationError, match="anonymous identifier"):
        ScopeBinding(scope_id="Customer Name", tenant_id="tenant-fixture")
    with pytest.raises(ValidationError, match="sha256"):
        SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash="raw identity",
            subject_category="coding_agent",
        )
    with pytest.raises(ValidationError, match="valid_until"):
        ValidTime(
            valid_from="2026-08-01T12:00:00Z",
            valid_until="2026-08-01T11:00:00Z",
        )
    with pytest.raises(ValidationError, match="prohibited_influence"):
        _memory(lifecycle_status=LifecycleStatus.QUARANTINED)
    with pytest.raises(ValidationError, match="purpose restriction"):
        _memory(purpose_restrictions=())


def test_ed25519_offline_verification_and_tamper_detection() -> None:
    signer = dev_signer(bytes(range(32)))
    memory = _memory(provider=signer)
    assert memory.signer["algorithm"] == "ed25519"
    assert verify_memory_object(memory)
    tampered = memory.model_copy(update={"content_hash": HASH_A})
    assert not verify_memory_object(tampered)


def test_cli_verifies_object_and_rejects_invalid_signature(tmp_path: Path) -> None:
    path = tmp_path / "memory.json"
    memory = _memory()
    path.write_text(json.dumps(memory.model_dump(mode="json")), encoding="utf-8")
    result = CliRunner().invoke(app, ["memory", "object", "verify", str(path)])
    assert result.exit_code == 0
    assert "verified" in result.stdout
    tampered = memory.model_copy(update={"signature": "fixture:bad"})
    path.write_text(json.dumps(tampered.model_dump(mode="json")), encoding="utf-8")
    result = CliRunner().invoke(app, ["memory", "object", "verify", str(path)])
    assert result.exit_code == 1
    assert "MEMORY_SIGNATURE_INVALID" in result.stdout
