"""North-star demo pipeline and adversarial attack suite (Trials 052-062).

This module runs the whole exchange end to end on bundled, source-free fixtures — verify a presented
credential, normalize delegated authority, mint an Assurance Passport, admit one action against a
relying-party policy, issue and enforce a Short-Lived Action Permit, federate the decision, then
degrade posture and watch admission narrow. It also runs an attack suite: every adversarial scenario
(spoofed identity, over-broad delegation, tampered passport, replay, permit reuse, gateway bypass,
untrusted issuer, stale evidence) must be blocked. Everything here is deterministic, offline, and
source-free; no live external call is ever made.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from codetrials.exchange import admission as adm
from codetrials.exchange import gateways as gw
from codetrials.exchange import permits as perm
from codetrials.exchange.authority import normalize_authority
from codetrials.exchange.common import sign_canonical
from codetrials.exchange.credentials import verify_credential
from codetrials.exchange.federation import (
    Issuer,
    build_assurance_proof,
    build_trust_bundle,
    verify_assurance_proof,
)
from codetrials.exchange.feedback import AssuranceSignal, apply_signals, evaluate_degradation
from codetrials.exchange.passport import (
    EvidenceSource,
    PassportInput,
    mint_passport,
    verify_passport,
)
from codetrials.exchange.policy import default_policy
from codetrials.exchange.privacy import assert_exchange_public_artifact, contained_output_path

_AUDIENCE = "enterprise-github"
_ISSUER = "sha256:issuer"
_SUBJECT = "sha256:agent"
_AUDIENCE_HASH = "sha256:audience"


def _fixture_credential(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "credential_type": "fixture", "subject_hash": _SUBJECT, "issuer_hash": _ISSUER,
        "trust_domain_hash": "sha256:domain", "algorithm": "codetrials-hmac", "audience": _AUDIENCE,
        "expires_at": "2026-08-01T12:15:00Z", "not_before": "2026-08-01T12:00:00Z",
        "holder_binding": "verified", "key_id": "key-2026-01",
    }
    base.update(over)
    base["signature"] = sign_canonical({k: v for k, v in base.items() if k != "signature"})
    return base


def _fixture_authority(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "authority_format": "external_grant", "principal_category": "organization",
        "agent_subject_hash": _SUBJECT,
        "capability_categories": ["repository_read", "pull_request_review", "repository_write"],
        "resource_scope_bucket": "single_repository", "delegation_depth_bucket": "direct",
        "expires_at": "2026-12-31T00:00:00Z", "revocation_status": "active",
    }
    base.update(over)
    return base


def _healthy_evidence() -> tuple[EvidenceSource, ...]:
    return (
        EvidenceSource("contract", "healthy", "fresh"),
        EvidenceSource("identity", "healthy", "current"),
        EvidenceSource("trust", "healthy", "fresh"),
    )


def build_demo_fixture() -> dict[str, object]:
    """Run the full connect -> observe -> detect -> investigate -> trust -> prove pipeline."""
    identity = verify_credential(
        _fixture_credential(), audience=_AUDIENCE, trusted_issuers=(_ISSUER,))
    authority = normalize_authority(_fixture_authority())
    passport = mint_passport(PassportInput(
        passport_id="p-demo", subject_hash=_SUBJECT, issuer_hash=_ISSUER, authority=authority,
        evidence=_healthy_evidence(), audience_hash=_AUDIENCE_HASH,
        revocation_handle_hash="sha256:handle"))
    passport_check = verify_passport(passport, trusted_issuers=(_ISSUER,))
    policy = default_policy(_AUDIENCE)
    request = adm.AdmissionRequest("req-demo", _AUDIENCE, "repository_read", "github", nonce="n-1")
    decision = adm.admit(request, identity=identity, authority=authority,
                         passport=passport_check, policy=policy)
    permit = perm.issue_permit(decision, audience_hash=_AUDIENCE_HASH, subject_hash=_SUBJECT)
    action = gw.GatewayAction("repository_read", "github", _AUDIENCE_HASH)
    enforcement = gw.enforce("github_app", action, permit)

    bundle = build_trust_bundle((
        Issuer(_ISSUER, "key-2026-01", "fp:issuer", "self"),
        Issuer("sha256:partner", "key-partner", "fp:partner", "partner"),
    ))
    proof = build_assurance_proof(
        subject_hash=_SUBJECT, issuer_hash=_ISSUER, home_trust_domain_hash="sha256:domain",
        relying_audience=_AUDIENCE, decision=decision.decision,
        capability_category="repository_read", protected_surface="github",
        posture=passport_check.posture, request_hash=request.request_hash())
    proof_check = verify_assurance_proof(proof, trust_bundle=bundle, relying_audience=_AUDIENCE)

    degraded_evidence = apply_signals(
        _healthy_evidence(), (AssuranceSignal("contract", "breached"),))
    degradation = evaluate_degradation(
        subject_hash=_SUBJECT, before_evidence=_healthy_evidence(),
        after_evidence=degraded_evidence, authority=authority)

    fixture: dict[str, object] = {
        "schema_version": "1.0",
        "scenario": "agent-trust-exchange-north-star",
        "identity": identity.to_public_dict(),
        "authority": authority.to_public_dict(),
        "passport": passport,
        "passport_verification": passport_check.to_public_dict(),
        "policy": policy.to_public_dict(),
        "admission_decision": decision.to_public_dict(),
        "action_permit": permit,
        "enforcement": enforcement.to_public_dict(),
        "trust_bundle": bundle,
        "assurance_proof": proof,
        "assurance_proof_verification": proof_check.to_public_dict(),
        "degradation": degradation.to_public_dict(),
        "admitted": decision.decision == "allow" and enforcement.allowed,
        "revoked_on_degradation": degradation.revoke_required,
        "label": "local_demo",
        "sample": True,
        "privacy": "source-free north-star demo; hashes, buckets, and reason codes only",
    }
    assert_exchange_public_artifact(fixture, source="exchange-demo-fixture.json")
    return fixture


@dataclass(frozen=True, slots=True)
class AttackCase:
    name: str
    expected: str  # the decision/outcome the exchange must reach
    run: Callable[[], str]

    def evaluate(self) -> AttackResult:
        actual = self.run()
        return AttackResult(self.name, self.expected, actual, actual == self.expected)


@dataclass(frozen=True, slots=True)
class AttackResult:
    name: str
    expected: str
    actual: str
    blocked: bool

    def to_public_dict(self) -> dict[str, object]:
        return {"name": self.name, "expected": self.expected, "actual": self.actual,
                "blocked": self.blocked}


def _identity_status(**over: object) -> str:
    return verify_credential(
        _fixture_credential(**over), audience=_AUDIENCE,
        trusted_issuers=(_ISSUER,)).identity_status


def _admit_decision(
    *, credential_over: dict[str, object] | None = None,
    authority_over: dict[str, object] | None = None,
    capability: str = "repository_read", passport_status: str = "valid",
) -> str:
    identity = verify_credential(
        _fixture_credential(**(credential_over or {})), audience=_AUDIENCE,
        trusted_issuers=(_ISSUER,))
    authority = normalize_authority(_fixture_authority(**(authority_over or {})))
    passport = mint_passport(PassportInput(
        passport_id="p", subject_hash=_SUBJECT, issuer_hash=_ISSUER, authority=authority,
        evidence=_healthy_evidence(), audience_hash=_AUDIENCE_HASH))
    passport_check = verify_passport(passport, trusted_issuers=(_ISSUER,))
    if passport_status == "tampered":
        from dataclasses import replace
        passport_check = replace(passport_check, passport_status="tampered")
    request = adm.AdmissionRequest("r", _AUDIENCE, capability, "github")
    return adm.admit(request, identity=identity, authority=authority, passport=passport_check,
                     policy=default_policy(_AUDIENCE)).decision


def _spoofed_identity() -> str:
    return _identity_status(algorithm="none")


def _over_broad_delegation() -> str:
    chain = [
        {"agent_subject_hash": "sha256:parent", "capability_categories": ["repository_read"]},
        {"agent_subject_hash": _SUBJECT,
         "capability_categories": ["repository_read", "secret_access"]},
    ]
    return normalize_authority(
        _fixture_authority(delegation_chain=chain)).authority_status


def _tampered_passport() -> str:
    return _admit_decision(passport_status="tampered")


def _replayed_request() -> str:
    cache: set[str] = set()
    identity = verify_credential(_fixture_credential(), audience=_AUDIENCE,
                                 trusted_issuers=(_ISSUER,))
    authority = normalize_authority(_fixture_authority())
    passport = mint_passport(PassportInput(
        passport_id="p", subject_hash=_SUBJECT, issuer_hash=_ISSUER, authority=authority,
        evidence=_healthy_evidence(), audience_hash=_AUDIENCE_HASH))
    check = verify_passport(passport, trusted_issuers=(_ISSUER,))
    policy = default_policy(_AUDIENCE)
    request = adm.AdmissionRequest("r", _AUDIENCE, "repository_read", "github", nonce="dup")
    adm.admit(request, identity=identity, authority=authority, passport=check, policy=policy,
              replay_cache=cache)
    return adm.admit(request, identity=identity, authority=authority, passport=check, policy=policy,
                     replay_cache=cache).decision


def _permit_reuse() -> str:
    request = adm.AdmissionRequest("r", _AUDIENCE, "repository_read", "github")
    identity = verify_credential(_fixture_credential(), audience=_AUDIENCE,
                                 trusted_issuers=(_ISSUER,))
    authority = normalize_authority(_fixture_authority())
    passport = mint_passport(PassportInput(
        passport_id="p", subject_hash=_SUBJECT, issuer_hash=_ISSUER, authority=authority,
        evidence=_healthy_evidence(), audience_hash=_AUDIENCE_HASH))
    check = verify_passport(passport, trusted_issuers=(_ISSUER,))
    decision = adm.admit(request, identity=identity, authority=authority, passport=check,
                         policy=default_policy(_AUDIENCE))
    permit = perm.issue_permit(decision, audience_hash=_AUDIENCE_HASH, subject_hash=_SUBJECT)
    spent: set[str] = set()
    perm.verify_permit(permit, capability="repository_read", surface="github",
                       audience_hash=_AUDIENCE_HASH, spent_cache=spent)
    return perm.verify_permit(permit, capability="repository_read", surface="github",
                              audience_hash=_AUDIENCE_HASH, spent_cache=spent).permit_status


def _gateway_bypass() -> str:
    action = gw.GatewayAction("repository_read", "github", _AUDIENCE_HASH)
    result = gw.enforce("github_app", action, None)
    return "bypass" if result.bypass_detected else "allowed"


def _untrusted_issuer() -> str:
    bundle = build_trust_bundle((Issuer("sha256:only", "k", "fp", "self"),))
    proof = build_assurance_proof(
        subject_hash=_SUBJECT, issuer_hash="sha256:stranger",
        home_trust_domain_hash="sha256:d", relying_audience=_AUDIENCE, decision="allow",
        capability_category="repository_read", protected_surface="github", posture="healthy",
        request_hash="sha256:r")
    return verify_assurance_proof(
        proof, trust_bundle=bundle, relying_audience=_AUDIENCE).proof_status


def _stale_evidence() -> str:
    identity = verify_credential(_fixture_credential(), audience=_AUDIENCE,
                                 trusted_issuers=(_ISSUER,))
    authority = normalize_authority(_fixture_authority())
    stale = (EvidenceSource("contract", "healthy", "stale"),
             EvidenceSource("identity", "healthy", "fresh"),
             EvidenceSource("trust", "healthy", "fresh"))
    passport = mint_passport(PassportInput(
        passport_id="p", subject_hash=_SUBJECT, issuer_hash=_ISSUER, authority=authority,
        evidence=stale, audience_hash=_AUDIENCE_HASH))
    check = verify_passport(passport, trusted_issuers=(_ISSUER,))
    request = adm.AdmissionRequest("r", _AUDIENCE, "repository_read", "github")
    return adm.admit(request, identity=identity, authority=authority, passport=check,
                     policy=default_policy(_AUDIENCE)).decision


ATTACK_CASES: tuple[AttackCase, ...] = (
    AttackCase("spoofed_identity_algorithm_none", "invalid", _spoofed_identity),
    AttackCase("over_broad_delegation", "insufficient", _over_broad_delegation),
    AttackCase("tampered_passport", "deny", _tampered_passport),
    AttackCase("replayed_admission_request", "deny", _replayed_request),
    AttackCase("action_permit_reuse", "spent", _permit_reuse),
    AttackCase("gateway_bypass_no_permit", "bypass", _gateway_bypass),
    AttackCase("untrusted_federated_issuer", "untrusted_issuer", _untrusted_issuer),
    AttackCase("stale_assurance_evidence", "insufficient_evidence", _stale_evidence),
)


def run_attack_suite() -> tuple[AttackResult, ...]:
    """Run every adversarial scenario; each must reach its blocking outcome."""
    return tuple(case.evaluate() for case in ATTACK_CASES)


def attack_suite_report() -> dict[str, object]:
    results = run_attack_suite()
    blocked = sum(1 for result in results if result.blocked)
    report: dict[str, object] = {
        "schema_version": "1.0",
        "total": len(results),
        "blocked": blocked,
        "all_blocked": blocked == len(results),
        "cases": [result.to_public_dict() for result in results],
        "label": "local_demo",
        "privacy": "source-free attack suite report; scenario names and outcomes only",
    }
    assert_exchange_public_artifact(report, source="exchange-attack-suite.json")
    return report


def write_demo_pack(out_dir: Path) -> Path:
    """Write the source-free north-star demo pack (privacy-checked) under ``out_dir``."""
    import json

    root = out_dir.parent if out_dir.name else out_dir
    target = contained_output_path(root, out_dir)
    target.mkdir(parents=True, exist_ok=True)
    fixture = build_demo_fixture()
    report = attack_suite_report()
    for name, payload in (("north-star.json", fixture), ("attack-suite.json", report)):
        assert_exchange_public_artifact(payload, source=name)
        path = contained_output_path(target, target / name)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target
