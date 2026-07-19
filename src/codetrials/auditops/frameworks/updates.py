"""Framework profile diff, impact, and migration helpers for AuditOps."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import cast

from codetrials.auditops.frameworks.registry import (
    AuditOpsControl,
    AuditOpsFrameworkProfile,
    framework_profile,
)
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj


def framework_diff(
    old: AuditOpsFrameworkProfile | str,
    new: AuditOpsFrameworkProfile | str,
) -> dict[str, object]:
    """Return a source-free framework/control diff."""

    old_profile = framework_profile(old) if isinstance(old, str) else old
    new_profile = framework_profile(new) if isinstance(new, str) else new
    old_controls = {control.control_id: control for control in old_profile.controls}
    new_controls = {control.control_id: control for control in new_profile.controls}
    added = sorted(set(new_controls) - set(old_controls))
    removed = sorted(set(old_controls) - set(new_controls))
    changed = sorted(
        control_id
        for control_id in set(old_controls) & set(new_controls)
        if _stable_control(old_controls[control_id]) != _stable_control(new_controls[control_id])
    )
    unchanged = sorted((set(old_controls) & set(new_controls)) - set(changed))
    impacted = sorted(set(added + removed + changed))
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "old_framework_id": old_profile.framework_id,
        "old_framework_version": old_profile.framework_version,
        "new_framework_id": new_profile.framework_id,
        "new_framework_version": new_profile.framework_version,
        "added_controls": added,
        "removed_controls": removed,
        "changed_controls": changed,
        "unchanged_count": len(unchanged),
        "affected_test_ids": [f"test-{control.removeprefix('ctl-')}" for control in impacted],
        "diff_hash": hash_obj(
            {
                "old": old_profile.profile_hash,
                "new": new_profile.profile_hash,
                "added": added,
                "removed": removed,
                "changed": changed,
            }
        ),
        "reason_codes": (
            ["AUDITOPS_RETEST_REQUIRED"] if impacted else ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        ),
        "privacy": "source-free framework diff; public control and test IDs only",
    }
    assert_auditops_public_artifact(payload, source="auditops-framework-diff.json")
    return payload


def affected_tests(diff: dict[str, object]) -> dict[str, object]:
    """Project a framework diff into affected AuditOps tests."""

    test_ids = sorted(str(item) for item in cast("list[object]", diff.get("affected_test_ids", [])))
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "affected_test_ids": test_ids,
        "affected_test_count": len(test_ids),
        "reason_codes": (
            ["AUDITOPS_RETEST_REQUIRED"] if test_ids else ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        ),
        "privacy": "source-free affected test projection",
    }
    assert_auditops_public_artifact(payload, source="auditops-affected-tests.json")
    return payload


def affected_records(
    diff: dict[str, object],
    records: Iterable[Mapping[str, object]] = (),
) -> dict[str, object]:
    """Return source-free records whose control set intersects a framework diff."""

    impacted_controls = set(
        str(item)
        for key in ("added_controls", "removed_controls", "changed_controls")
        for item in cast("list[object]", diff.get(key, []))
    )
    affected: list[dict[str, object]] = []
    for record in records:
        controls = {str(item) for item in cast("list[object]", record.get("control_ids", []))}
        if controls & impacted_controls:
            affected.append(
                {
                    "record_hash": str(record.get("record_hash", "unknown")),
                    "affected_control_count": len(controls & impacted_controls),
                }
            )
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "affected_records": sorted(affected, key=lambda item: str(item["record_hash"])),
        "affected_record_count": len(affected),
        "reason_codes": (
            ["AUDITOPS_RETEST_REQUIRED"]
            if affected
            else ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        ),
        "privacy": "source-free affected record projection; record hashes only",
    }
    assert_auditops_public_artifact(payload, source="auditops-affected-records.json")
    return payload


def migration_plan(diff: dict[str, object]) -> dict[str, object]:
    """Build a deterministic source-free framework migration plan."""

    tests = affected_tests(diff)
    affected = cast("list[str]", tests["affected_test_ids"])
    steps = [
        "review framework-profile limitations",
        "refresh capability scope if material agent behavior changed",
    ]
    if affected:
        steps.extend(
            [
                "compile updated technical test plan",
                "obtain explicit human approval before live or observed execution",
                "retest affected controls",
                "supersede stale technical testing records without overwriting history",
            ]
        )
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "migration_required": bool(affected),
        "affected_test_ids": affected,
        "steps": steps,
        "reason_codes": (
            ["AUDITOPS_RETEST_REQUIRED"] if affected else ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        ),
        "privacy": "source-free framework migration plan",
    }
    assert_auditops_public_artifact(payload, source="auditops-framework-migration-plan.json")
    return payload


def _stable_control(control: AuditOpsControl) -> dict[str, object]:
    payload = control.to_public_dict()
    payload.pop("generated_at", None)
    return payload
