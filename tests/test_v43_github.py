# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false
"""v4.3 Phase 5: GitHub webhook hardening, normalization, profiles, check runs, re-evaluation."""

from __future__ import annotations

import hashlib
import hmac
import json

from codetrials.exchange import evidence_manifest, issuers, passport_v2, signing
from codetrials.exchange import policy_v2 as pol
from codetrials.exchange import trust_bundle as tb
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.evidence_manifest import EvidenceEntry
from codetrials.exchange.github_adapter import (
    evaluate_github,
    needs_reevaluation,
    normalize_github_event,
    verify_github_webhook,
)
from codetrials.exchange.privacy import assert_exchange_public_artifact
from codetrials.exchange.replay import RevocationStore

_ISSUER = "vendor-a"
_AUDIENCE = "enterprise-github"


def _signer():
    return signing.dev_signer(bytes(range(32)))


def _manifest():
    return evidence_manifest.build_manifest([
        EvidenceEntry("identity", "sha256:id", freshness_status="fresh"),
        EvidenceEntry("change", "sha256:ch", freshness_status="fresh"),
        EvidenceEntry("contract", "sha256:co", freshness_status="fresh"),
        EvidenceEntry("trust", "sha256:tr", freshness_status="fresh"),
    ])


def _authority():
    return DelegatedAuthority(
        sponsor_category="organization", delegator_category="service", vendor_id=_ISSUER,
        agent_subject_hash="sha256:agent", task_category="code_review",
        resource_category="repository",
        granted_scopes=("repository_read", "pull_request_review", "workflow_modify"))


def _passport(signer, profiles=("github_metadata_read", "github_pr_write")):
    return passport_v2.mint_passport(passport_v2.PassportSpec(
        passport_id="p-1", issuer_id=_ISSUER,
        subject=passport_v2.PassportSubject("sha256:agent", "coding_agent", "sha256:rel"),
        authority=_authority(), evidence_manifest=_manifest(), assurance_profiles=profiles,
        objective_statuses={"x": "met"}), signer)


def _bundle(signer):
    metadata = issuers.build_issuer_metadata(
        issuer_id=_ISSUER, display_category="vendor", provider=signer)
    return tb.import_issuer(tb.TrustBundle(bundle_id="ent-1"), metadata)


def _event(**over):
    base = {
        "installation_category": "org_app", "org_hash": "sha256:org", "repo_hash": "sha256:repo",
        "pr_hash": "sha256:pr", "commit_hash": "sha256:c", "actor_category": "agent",
        "agent_vendor_category": "code_review_vendor", "event_category": "pull_request",
        "proposed_action": "pr_write", "attribution_confidence": "high",
    }
    base.update(over)
    return base


def _evaluate(event, signer, profiles=("github_metadata_read", "github_pr_write"),
              revocations=None):
    request = normalize_github_event(event)
    return evaluate_github(
        request, passport_envelope=_passport(signer, profiles), bundle=_bundle(signer),
        policy=pol.default_policy_v2(_AUDIENCE, _ISSUER), authority=_authority(),
        manifest=_manifest(), issuer_id=_ISSUER, key_id=signer.key_id(), revocations=revocations)


def test_webhook_verification_reuses_live_helper() -> None:
    secret = "whsec"
    body = json.dumps({"action": "opened"}).encode("utf-8")
    good_sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    good = verify_github_webhook(
        {"X-GitHub-Event": "pull_request", "X-GitHub-Delivery": "d-1",
         "X-Hub-Signature-256": good_sig}, body, secret)
    assert good["signature_status"] == "valid"
    assert good["secret_persisted"] is False and good["body_persisted"] is False
    # An invalid signature is rejected before business logic.
    bad = verify_github_webhook(
        {"X-GitHub-Event": "pull_request", "X-GitHub-Delivery": "d-2",
         "X-Hub-Signature-256": "sha256=deadbeef"}, body, secret)
    assert bad["signature_status"] != "valid"


def test_normalization_is_source_free() -> None:
    request = normalize_github_event(_event())
    public = request.to_public_dict()
    assert_exchange_public_artifact(public, source="gh-request.json")
    # A workflow change is normalized to the workflow_change action + stricter profile.
    wf = normalize_github_event(_event(workflow_change=True))
    assert wf.action_profile() == "github_workflow_change"


def test_pr_write_admits_workflow_change_refused() -> None:
    signer = _signer()
    # Ordinary PR write with a supporting passport -> admit (success check).
    ok = _evaluate(_event(proposed_action="pr_write"), signer)
    assert ok.decision == "admit"
    assert ok.check_conclusion == "success"
    assert_exchange_public_artifact(ok.check_run_preview(), source="gh-check.json")
    # Workflow change with a passport that lacks that profile -> refuse (failure check).
    refused = _evaluate(_event(workflow_change=True), signer,
                        profiles=("github_metadata_read", "github_pr_write"))
    assert refused.decision == "refuse"
    assert refused.check_conclusion == "failure"


def test_unknown_authorship_requires_approval() -> None:
    signer = _signer()
    decision = _evaluate(_event(actor_category="unknown", proposed_action="pr_write"), signer)
    assert decision.decision == "approval_required"
    assert decision.check_conclusion == "action_required"


def test_revocation_blocks_previously_admitted() -> None:
    signer = _signer()
    revoked = RevocationStore().with_passport("p-1")
    decision = _evaluate(_event(proposed_action="pr_write"), signer, revocations=revoked)
    assert decision.decision == "refuse"


def test_reevaluation_triggers() -> None:
    assert needs_reevaluation(["head_sha_changed"])
    assert needs_reevaluation(["key_or_issuer_revoked", "unrelated"])
    assert not needs_reevaluation(["nothing_relevant"])
    assert not needs_reevaluation("not-a-list")


def test_check_run_preview_is_dry_run_and_source_free() -> None:
    signer = _signer()
    preview = _evaluate(_event(proposed_action="pr_write"), signer).check_run_preview()
    assert preview["dry_run"] is True and preview["published"] is False
    assert_exchange_public_artifact(preview, source="gh-check.json")
