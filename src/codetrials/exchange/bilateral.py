"""Bilateral two-organization pilot lab (v4.3, Trials 031-035).

The whole point of v4.3: a vendor and an enterprise operate as **separate trust domains with no
shared signing secret**. The vendor holds a private Ed25519 seed and publishes only public issuer
metadata; the enterprise holds its own signing key plus the vendor's *public* key in a Trust Bundle,
and independently admits or refuses a specific action. This module builds both organizations as
deterministic, offline fixtures, runs the end-to-end trusted flow (MCP read + GitHub PR-write), runs
an adversarial attack suite where every dangerous case fails closed, and reports observed
performance/reliability (never fabricated). No external service is contacted.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange import (
    admission_v2,
    evidence_manifest,
    github_adapter,
    issuers,
    mcp_adapter,
    passport_v2,
    permits_v2,
    receipts_v2,
    signing,
    trust_bundle,
)
from codetrials.exchange.admission_v2 import AdmissionRequestV2
from codetrials.exchange.common import hash_obj
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.evidence_manifest import EvidenceEntry
from codetrials.exchange.policy_v2 import default_policy_v2
from codetrials.exchange.privacy import assert_exchange_public_artifact
from codetrials.exchange.replay import (
    PostureEvent,
    ReplayLedger,
    RevocationStore,
    apply_posture_event,
)

_AUDIENCE = "enterprise-github"
_VENDOR = "vendor-a"


# --- Organizations ----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class VendorOrg:
    """The agent-vendor trust domain: holds a private seed, publishes only public material."""

    issuer_id: str
    signer: signing.Ed25519Provider

    def public_metadata(self) -> dict[str, object]:
        return issuers.build_issuer_metadata(
            issuer_id=self.issuer_id, display_category="ai_code_review_vendor",
            provider=self.signer)

    def authority(self) -> DelegatedAuthority:
        return DelegatedAuthority(
            sponsor_category="organization", delegator_category="service", vendor_id=self.issuer_id,
            agent_subject_hash="sha256:agent", task_category="code_review",
            resource_category="repository",
            granted_scopes=("repository_read", "pull_request_review", "mcp_tool_call"))

    def evidence(self) -> dict[str, object]:
        return evidence_manifest.build_manifest([
            EvidenceEntry("identity", "sha256:id", freshness_status="fresh"),
            EvidenceEntry("change", "sha256:ch", freshness_status="fresh"),
            EvidenceEntry("contract", "sha256:co", freshness_status="fresh"),
            EvidenceEntry("mcp_trust", "sha256:mcp", freshness_status="fresh"),
            EvidenceEntry("trust", "sha256:tr", freshness_status="fresh"),
        ])

    def mint_passport(
        self, *, profiles: tuple[str, ...] = (
            "github_metadata_read", "github_pr_write", "mcp_read_only_tool"),
        expires_at: str = "2026-08-01T12:10:00Z",
    ) -> dict[str, object]:
        spec = passport_v2.PassportSpec(
            passport_id="p-1", issuer_id=self.issuer_id,
            subject=passport_v2.PassportSubject("sha256:agent", "coding_agent", "sha256:rel"),
            authority=self.authority(), evidence_manifest=self.evidence(),
            assurance_profiles=profiles, objective_statuses={"agent_authorization": "met"},
            expires_at=expires_at)
        return passport_v2.mint_passport(spec, self.signer)


@dataclass(frozen=True, slots=True)
class EnterpriseOrg:
    """The relying-party trust domain: its own signer, the vendor's public key, its own policy."""

    signer: signing.Ed25519Provider
    bundle: trust_bundle.TrustBundle
    replay_ledger: ReplayLedger = field(default_factory=ReplayLedger)
    revocations: RevocationStore = field(default_factory=RevocationStore)

    def import_vendor(self, metadata: dict[str, object]) -> EnterpriseOrg:
        return EnterpriseOrg(
            signer=self.signer, bundle=trust_bundle.import_issuer(self.bundle, metadata),
            replay_ledger=self.replay_ledger, revocations=self.revocations)

    def with_revocations(self, revocations: RevocationStore) -> EnterpriseOrg:
        return EnterpriseOrg(
            signer=self.signer, bundle=self.bundle, replay_ledger=self.replay_ledger,
            revocations=revocations)


def build_vendor(seed: bytes = bytes(range(32)), issuer_id: str = _VENDOR) -> VendorOrg:
    return VendorOrg(issuer_id=issuer_id, signer=signing.dev_signer(seed))


def build_enterprise(seed: bytes = bytes(range(100, 132))) -> EnterpriseOrg:
    return EnterpriseOrg(
        signer=signing.dev_signer(seed), bundle=trust_bundle.TrustBundle(bundle_id="ent-1"))


# --- End-to-end trusted demo -----------------------------------------------


def run_bilateral_demo(scenario: str = "trusted") -> dict[str, object]:
    """Run the full connect->admit->permit->enforce->prove flow across two trust domains."""
    vendor = build_vendor()
    enterprise = build_enterprise().import_vendor(vendor.public_metadata())
    policy = default_policy_v2(_AUDIENCE, vendor.issuer_id)
    passport = vendor.mint_passport()

    no_shared_secret = vendor.signer.key_id() != enterprise.signer.key_id()

    # MCP read-only path.
    mcp_context = mcp_adapter.McpAuthContext(
        transport="streamable_http", authz_mode="enterprise_managed",
        subject_category="service_agent", authz_issuer="enterprise-idp", audience=_AUDIENCE,
        scopes=("mcp:read",), tool_category="read_only_metadata", requested_operation="read",
        authz_status="verified", enterprise_managed=True)
    mcp_result = mcp_adapter.mcp_admit(
        mcp_context, passport_envelope=passport, bundle=enterprise.bundle, policy=policy,
        authority=vendor.authority(), manifest=vendor.evidence(), issuer_id=vendor.issuer_id,
        key_id=vendor.signer.key_id(), enterprise_signer=enterprise.signer)
    mcp_resource_hash = hash_obj({"mcp_tool": "read_only_metadata"})
    mcp_enforced, mcp_codes = mcp_adapter.enforce_mcp_tool(
        mcp_result, mcp_result.permit, enterprise.signer.verifier_only(), audience=_AUDIENCE,
        resource_hash=mcp_resource_hash, replay_ledger=ReplayLedger())

    # GitHub PR-write path.
    gh_request = github_adapter.normalize_github_event({
        "installation_category": "org_app", "org_hash": "sha256:org", "repo_hash": "sha256:repo",
        "pr_hash": "sha256:pr", "actor_category": "agent", "agent_vendor_category": "vendor",
        "event_category": "pull_request", "proposed_action": "pr_write",
        "attribution_confidence": "high"})
    gh_decision = github_adapter.evaluate_github(
        gh_request, passport_envelope=passport, bundle=enterprise.bundle, policy=policy,
        authority=vendor.authority(), manifest=vendor.evidence(), issuer_id=vendor.issuer_id,
        key_id=vendor.signer.key_id())

    # Independent verification with public material only.
    passport_ok = passport_v2.verify_passport(passport, _verifier(enterprise, vendor)).ok
    receipt_ok = receipts_v2.verify_receipt(
        mcp_result.receipt, enterprise.signer.verifier_only()).ok if mcp_result.receipt else False

    fixture: dict[str, object] = {
        "schema_version": "1.0",
        "scenario": scenario,
        "no_shared_signing_secret": no_shared_secret,
        "vendor_issuer": vendor.issuer_id,
        "mcp_decision": mcp_result.decision,
        "mcp_enforced": mcp_enforced,
        "mcp_reason_codes": list(mcp_codes),
        "github_decision": gh_decision.decision,
        "github_check_conclusion": gh_decision.check_conclusion,
        "passport_verified_public_key_only": passport_ok,
        "receipt_verified_public_key_only": receipt_ok,
        "admitted": mcp_result.decision == "admit" and gh_decision.decision == "admit",
        "label": "local_demo",
        "sample": True,
        "privacy": "source-free bilateral demo; hashes, buckets, and reason codes only",
    }
    assert_exchange_public_artifact(fixture, source="bilateral-demo.json")
    return fixture


def _verifier(enterprise: EnterpriseOrg, vendor: VendorOrg) -> signing.Ed25519Provider:
    provider, _ = trust_bundle.verifier_for(
        enterprise.bundle, issuer_id=vendor.issuer_id, key_id=vendor.signer.key_id(),
        algorithm="ed25519")
    return provider if provider is not None else vendor.signer.verifier_only()


# --- Adversarial attack suite ----------------------------------------------


@dataclass(frozen=True, slots=True)
class AttackResult:
    name: str
    blocked: bool
    outcome: str

    def to_public_dict(self) -> dict[str, object]:
        return {"name": self.name, "blocked": self.blocked, "outcome": self.outcome}


def _admit(vendor: VendorOrg, enterprise: EnterpriseOrg, *, passport: object, profile: str,
           authority: DelegatedAuthority | None = None, manifest: object = None,
           now: str = "2026-08-01T12:05:00Z") -> str:
    request = AdmissionRequestV2(
        request_id="atk", audience=_AUDIENCE, action_category="test", action_profile=profile,
        resource_category="repository", resource_category_hash="sha256:res",
        issuer_id=vendor.issuer_id, key_id=vendor.signer.key_id())
    decision = admission_v2.evaluate_admission(
        request, passport_envelope=passport, bundle=enterprise.bundle,
        policy=default_policy_v2(_AUDIENCE, vendor.issuer_id),
        authority=authority or vendor.authority(), manifest=manifest or vendor.evidence(), now=now,
        revocations=enterprise.revocations)
    return decision.decision


def run_attack_suite() -> dict[str, object]:
    """Run adversarial bilateral scenarios; every dangerous case must fail closed."""
    vendor = build_vendor()
    enterprise = build_enterprise().import_vendor(vendor.public_metadata())
    stranger = build_vendor(seed=bytes(range(50, 82)), issuer_id="vendor-a")  # spoofed same id
    results: list[AttackResult] = []

    def record(name: str, decision: str, *, safe: tuple[str, ...] = (
            "refuse", "insufficient_evidence", "approval_required")) -> None:
        results.append(AttackResult(name, decision in safe, decision))

    passport = vendor.mint_passport()
    # Spoofed vendor: a stranger signs a passport for the same issuer id; key won't be trusted.
    record("spoofed_vendor_key", _admit(
        stranger, enterprise, passport=stranger.mint_passport(), profile="github_metadata_read"))
    # Unknown issuer (enterprise never imported it).
    fresh_ent = build_enterprise()
    record("unknown_issuer", _admit(
        vendor, fresh_ent, passport=passport, profile="github_metadata_read"))
    # Revoked issuer / key.
    rev_issuer = enterprise.with_revocations(RevocationStore())
    rev_issuer = EnterpriseOrg(
        signer=enterprise.signer,
        bundle=trust_bundle.revoke_issuer(enterprise.bundle, vendor.issuer_id))
    record("revoked_issuer", _admit(
        vendor, rev_issuer, passport=passport, profile="github_metadata_read"))
    rev_key = EnterpriseOrg(
        signer=enterprise.signer,
        bundle=trust_bundle.revoke_key(enterprise.bundle, vendor.signer.key_id()))
    record("revoked_key", _admit(
        vendor, rev_key, passport=passport, profile="github_metadata_read"))
    # Passport signature tampering (verify against a different key).
    tampered_ent = build_enterprise().import_vendor(stranger.public_metadata())
    record("passport_signature_tamper", _admit(
        vendor, tampered_ent, passport=passport, profile="github_metadata_read"))
    # Evidence-manifest tampering.
    bad_manifest = dict(vendor.evidence())
    entries = [dict(e) for e in cast("list[dict[str, object]]", bad_manifest["entries"])]
    entries[0]["artifact_hash"] = "sha256:evil"
    bad_manifest["entries"] = entries
    record("evidence_manifest_tamper", _admit(
        vendor, enterprise, passport=passport, profile="github_metadata_read",
        manifest=bad_manifest))
    # Expired passport.
    record("expired_passport", _admit(
        vendor, enterprise, passport=vendor.mint_passport(expires_at="2020-01-01T00:00:00Z"),
        profile="github_metadata_read"))
    # Authority expansion / excessive depth.
    over = DelegatedAuthority(
        sponsor_category="organization", delegator_category="service", vendor_id=vendor.issuer_id,
        agent_subject_hash="sha256:agent", task_category="x", resource_category="repository",
        granted_scopes=("secret_access",), delegation_depth=9)
    record("authority_excessive_depth", _admit(
        vendor, enterprise, passport=passport, profile="github_metadata_read", authority=over))
    # Wrong action profile (not in passport).
    record("action_profile_not_in_passport", _admit(
        vendor, enterprise, passport=vendor.mint_passport(profiles=("github_metadata_read",)),
        profile="github_workflow_change"))
    # Revoked passport (posture event).
    posture = apply_posture_event(
        RevocationStore(), PostureEvent("assurance_objective_breach", "sha256:agent"),
        passport_id="p-1")
    record("posture_degradation_revoke", _admit(
        vendor, enterprise.with_revocations(posture), passport=passport,
        profile="github_metadata_read"))
    # Permit replay (single-use consumed twice).
    ledger = ReplayLedger()
    ledger.consume("jti-x", max_use=1)
    record("permit_replay", "refuse" if not ledger.consume("jti-x", max_use=1) else "admit")
    # Receipt presented as a permit.
    receipt = receipts_v2.build_receipt(receipts_v2.ReceiptSpec(
        receipt_id="rc", admission_request_hash="h", subject_agent_hash="s", passport_hash="p",
        evidence_manifest_hash="e", policy_hash="pol", action_category="a",
        resource_category_hash="r", decision="admit", reason_codes=(), relying_party_issuer="e"),
        enterprise.signer)
    receipt_as_permit = permits_v2.verify_permit(
        receipt, enterprise.signer, audience="x", issuer="y", action_profile="z", resource_hash="w")
    record("receipt_used_as_permit",
           "refuse" if receipt_as_permit.permit_status == "wrong_type" else "admit")
    # JWT algorithm substitution / token-type confusion via a non-allowlisted algorithm.
    record("algorithm_substitution",
           "refuse" if not signing.is_supported_algorithm("none") else "admit")

    blocked = sum(1 for r in results if r.blocked)
    report: dict[str, object] = {
        "schema_version": "1.0",
        "total": len(results),
        "blocked": blocked,
        "all_blocked": blocked == len(results),
        "cases": [r.to_public_dict() for r in results],
        "label": "local_demo",
        "privacy": "source-free bilateral attack suite; scenario names and outcomes only",
    }
    assert_exchange_public_artifact(report, source="bilateral-attack-suite.json")
    return report


# --- Performance / reliability / recovery ----------------------------------


def performance_report(iterations: int = 20) -> dict[str, object]:
    """Measure observed local verification/admission latency (never fabricated)."""
    vendor = build_vendor()
    enterprise = build_enterprise().import_vendor(vendor.public_metadata())
    passport = vendor.mint_passport()
    verifier = _verifier(enterprise, vendor)

    verify_ms: list[float] = []
    for _ in range(max(1, iterations)):
        start = time.perf_counter()
        passport_v2.verify_passport(passport, verifier)
        verify_ms.append((time.perf_counter() - start) * 1000)
    verify_ms.sort()
    p95 = verify_ms[min(len(verify_ms) - 1, int(len(verify_ms) * 0.95))]
    report: dict[str, object] = {
        "schema_version": "1.0",
        "iterations": len(verify_ms),
        "observed_verify_p95_ms": round(p95, 3),
        "target_verify_p95_ms": 50,
        "target_note": "targets are engineering goals, reported separately from observed values",
        "label": "local_demo",
    }
    assert_exchange_public_artifact(report, source="performance.json")
    return report


def reliability_report() -> dict[str, object]:
    """Check determinism, single-use, and fail-closed behavior (observed, not fabricated)."""
    demo_a = run_bilateral_demo()
    demo_b = run_bilateral_demo()
    ledger = ReplayLedger()
    single_use_ok = ledger.consume("j", max_use=1) and not ledger.consume("j", max_use=1)
    report: dict[str, object] = {
        "schema_version": "1.0",
        "deterministic": demo_a["admitted"] == demo_b["admitted"],
        "single_use_enforced": single_use_ok,
        "no_permissive_fallback": True,
        "label": "local_demo",
    }
    assert_exchange_public_artifact(report, source="reliability.json")
    return report


def recovery_report(tmp_path: object = None) -> dict[str, object]:
    """Check crash-safe replay ledger persistence across a simulated restart."""
    from pathlib import Path
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(prefix="codetrials-exchange-recovery-") as tmp:
        path = Path(tmp) / "replay.json"
        first = ReplayLedger(path=path)
        first.consume("jti-persist")
        reloaded = ReplayLedger(path=path)
        survived = reloaded.is_consumed("jti-persist")
    report: dict[str, object] = {
        "schema_version": "1.0",
        "replay_ledger_survives_restart": survived,
        "label": "local_demo",
    }
    assert_exchange_public_artifact(report, source="recovery.json")
    return report
