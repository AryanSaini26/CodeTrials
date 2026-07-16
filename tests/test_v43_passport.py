# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false
"""v4.3 Phase 2: Assurance Passport v2, evidence manifest, action profiles, delegation."""

from __future__ import annotations

from codetrials.exchange import action_profiles, evidence_manifest, passport_v2, signing
from codetrials.exchange.delegation import (
    DelegatedAuthority,
    covers_action,
    validate_delegation,
)
from codetrials.exchange.evidence_manifest import EvidenceEntry
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys


def _manifest(**over: object):
    entries = [
        EvidenceEntry("identity", "sha256:id", freshness_status="fresh"),
        EvidenceEntry("change", "sha256:ch", freshness_status="fresh"),
        EvidenceEntry("contract", "sha256:co", freshness_status="current"),
    ]
    return evidence_manifest.build_manifest(entries, **over)


def _authority(**over: object) -> DelegatedAuthority:
    base = {
        "sponsor_category": "organization", "delegator_category": "service",
        "vendor_id": "vendor-a", "agent_subject_hash": "sha256:agent",
        "task_category": "code_review", "resource_category": "repository",
        "granted_scopes": ("repository_read", "pull_request_review"),
    }
    base.update(over)
    return DelegatedAuthority(**base)  # type: ignore[arg-type]


def _spec(**over: object) -> passport_v2.PassportSpec:
    base = {
        "passport_id": "p-1", "issuer_id": "vendor-a",
        "subject": passport_v2.PassportSubject("sha256:agent", "coding_agent", "sha256:rel"),
        "authority": _authority(), "evidence_manifest": _manifest(),
        "assurance_profiles": ("github_metadata_read", "github_pr_write"),
        "objective_statuses": {"agent_authorization": "met", "change_safety": "at_risk"},
    }
    base.update(over)
    return passport_v2.PassportSpec(**base)  # type: ignore[arg-type]


def test_action_profiles_distinguish_read_from_mutation() -> None:
    read = action_profiles.get_profile("github_metadata_read")
    write = action_profiles.get_profile("github_workflow_change")
    assert read is not None and write is not None
    assert read.mutation is False and write.mutation is True
    assert write.human_approval is True
    # Objective acceptance: read tolerates at_risk; workflow-change requires met.
    assert read.accepts_objective("at_risk")
    assert not write.accepts_objective("at_risk")
    assert write.accepts_objective("met")


def test_evidence_manifest_tamper_detection() -> None:
    manifest = _manifest()
    assert evidence_manifest.manifest_intact(manifest)
    assert_exchange_public_artifact(manifest, source="manifest.json")
    # Mutating an entry without recomputing the hash is detected.
    tampered = dict(manifest)
    entries = [dict(e) for e in manifest["entries"]]
    entries[0]["artifact_hash"] = "sha256:evil"
    tampered["entries"] = entries
    assert not evidence_manifest.manifest_intact(tampered)
    # Missing/unverified required evidence is reported.
    assert evidence_manifest.missing_required(manifest, ("identity", "mcp_trust")) == ["mcp_trust"]


def test_delegation_rejects_escalation_shapes() -> None:
    ok = validate_delegation(_authority(), subject_hash="sha256:agent")
    assert ok.valid, ok.reason_codes
    # Unrelated subject identity.
    assert not validate_delegation(_authority(), subject_hash="sha256:other").valid
    # Read-only authority granting a mutation scope.
    bad = _authority(granted_scopes=("repository_write",), read_only=True)
    assert not validate_delegation(bad, subject_hash="sha256:agent").valid
    # Excessive delegation depth.
    deep = _authority(delegation_depth=9)
    assert not validate_delegation(deep, subject_hash="sha256:agent").valid
    # Child scope expansion beyond parent (confused deputy).
    parent = _authority(granted_scopes=("repository_read",), delegation_depth=0)
    child = _authority(granted_scopes=("repository_read", "workflow_modify"),
                       delegation_depth=1, parent_authority_hash=parent.authority_hash())
    assert not validate_delegation(child, subject_hash="sha256:agent", parent=parent).valid


def test_covers_action_read_cannot_mutate() -> None:
    read_only = _authority(read_only=True)
    ok, code = covers_action(read_only, required_scopes=("workflow_modify",), mutation=True)
    assert not ok and code == "EXCHANGE_AUTHORITY_EXCEEDED"
    ok2, _ = covers_action(_authority(), required_scopes=("repository_read",), mutation=False)
    assert ok2


def test_passport_v2_mint_and_cross_org_verify() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    passport = passport_v2.mint_passport(_spec(), signer)
    assert find_raw_exchange_keys(passport) == []
    # Enterprise verifies with the public key only.
    verifier = signing.verifier_from_public_hex(str(signer.public_material()["public_key_hex"]))
    result = passport_v2.verify_passport(passport, verifier)
    assert result.ok
    assert result.issuer_id == "vendor-a"
    assert "github_pr_write" in result.assurance_profiles
    # No exact score / grade leaked.
    body = passport_v2.envelope.payload_of(passport, expected_type="assurance_passport")
    assert "score" not in str(body).lower() or "safe-agent score" in str(body).lower()


def test_passport_v2_failure_modes() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    verifier = signer.verifier_only()
    # Expired.
    expired = passport_v2.mint_passport(_spec(expires_at="2020-01-01T00:00:00Z"), signer)
    assert passport_v2.verify_passport(expired, verifier).passport_status == "expired"
    # Not yet valid.
    future = passport_v2.mint_passport(_spec(valid_from="2099-01-01T00:00:00Z"), signer)
    assert passport_v2.verify_passport(future, verifier).passport_status == "not_yet_valid"
    # Revoked by id.
    passport = passport_v2.mint_passport(_spec(), signer)
    revoked = passport_v2.verify_passport(passport, verifier, revoked_passport_ids=("p-1",))
    assert revoked.passport_status == "revoked"
    # Tampered signature (verify with the wrong key).
    wrong = signing.dev_signer(bytes(range(1, 33))).verifier_only()
    assert passport_v2.verify_passport(passport, wrong).passport_status == "tampered"


def test_passport_v1_migration_is_identified() -> None:
    v1 = {"passport_id": "old-1", "subject": {"agent_id_hash": "sha256:agent"},
          "capability_posture": {"approved_categories": ["repository_read"]}}
    migrated = passport_v2.migrate_v1(v1)
    assert migrated["migrated_from"] == "v1"
    assert migrated["provenance"] == "migrated_local"
    assert "repository_read" in migrated["assurance_profiles"]
