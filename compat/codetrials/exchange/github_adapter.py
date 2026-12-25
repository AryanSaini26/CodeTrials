"""GitHub relying-party enforcement (v4.3, Trials 026-030).

Reuses the existing v3.4 webhook verification (`live.webhook.verify_request`: X-Hub-Signature-256
constant-time comparison, delivery-id dedup, no raw-body/secret persistence) and adds v4.3 admission
on top. GitHub events are normalized into source-free Admission Requests (hashes, categories, and
buckets only — never repository names, URLs, or raw payload fields), stronger action profiles are
required for more consequential actions (workflow-file and protected-path changes, merges);
decisions are surfaced as GitHub Check Run previews; a decision is re-evaluated when the PR or trust
changes. Publishing stays dry-run and confirm-gated; nothing merges automatically.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

from codetrials.exchange import admission_v2
from codetrials.exchange.admission_v2 import AdmissionRequestV2
from codetrials.exchange.common import hash_obj
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.policy_v2 import RelyingPartyPolicyV2
from codetrials.exchange.replay import RevocationStore
from codetrials.exchange.trust_bundle import TrustBundle

# Map a normalized GitHub event/action to a v4.3 action profile.
_EVENT_PROFILE: dict[str, str] = {
    "metadata_read": "github_metadata_read",
    "pr_comment": "github_pr_write",
    "pr_write": "github_pr_write",
    "protected_path_write": "github_workflow_change",
    "workflow_change": "github_workflow_change",
    "check_publish": "github_pr_write",
    "merge_approval": "github_merge_gate",
    "merge_execution": "github_merge_gate",
    "release_change": "github_workflow_change",
}

# GitHub Check Run conclusions per admission decision.
_CHECK_CONCLUSION: dict[str, str] = {
    "admit": "success",
    "approval_required": "action_required",
    "insufficient_evidence": "neutral",
    "refuse": "failure",
}

# PR changes that force re-evaluation of a prior decision.
REEVALUATION_TRIGGERS: tuple[str, ...] = (
    "head_sha_changed",
    "passport_expired",
    "evidence_freshness_crossed",
    "policy_version_changed",
    "authority_changed",
    "posture_event",
    "key_or_issuer_revoked",
    "workflow_or_protected_path_scope_changed",
    "previous_permit_expired",
)


def verify_github_webhook(
    headers: dict[str, object], body: bytes, secret: str | None, *,
    dedup_state_path: Path | None = None,
) -> dict[str, object]:
    """Verify a GitHub webhook (signature + dedup) via the existing v3.4 helper (no raw persist)."""
    from codetrials.live.webhook import verify_request

    return verify_request(
        headers=headers, body=body, secret=secret, dedup_state_path=dedup_state_path)


@dataclass(frozen=True, slots=True)
class GithubAdmissionRequest:
    """A source-free normalization of a GitHub event into an admission request."""

    installation_category: str
    org_hash: str
    repo_hash: str
    pr_hash: str
    commit_hash: str
    actor_category: str  # agent | human | hybrid | unknown
    agent_vendor_category: str
    event_category: str
    proposed_action: str
    protected_path_category: str = "none"
    workflow_change: bool = False
    merge_intent: bool = False
    existing_check_state: str = "none"
    attribution_confidence: str = "medium"  # low | medium | high

    def action_profile(self) -> str:
        if self.workflow_change:
            return "github_workflow_change"
        return _EVENT_PROFILE.get(self.proposed_action, "github_workflow_change")

    def resource_hash(self) -> str:
        return hash_obj({"repo": self.repo_hash, "pr": self.pr_hash})

    def to_public_dict(self) -> dict[str, object]:
        return {
            "installation_category": self.installation_category,
            "org_hash": self.org_hash, "repo_hash": self.repo_hash, "pr_hash": self.pr_hash,
            "actor_category": self.actor_category,
            "agent_vendor_category": self.agent_vendor_category,
            "event_category": self.event_category, "proposed_action": self.proposed_action,
            "protected_path_category": self.protected_path_category,
            "workflow_change": self.workflow_change, "merge_intent": self.merge_intent,
            "attribution_confidence": self.attribution_confidence,
        }


def normalize_github_event(event: object) -> GithubAdmissionRequest:
    """Normalize a source-free GitHub event summary into an admission request. Fails closed."""
    data = cast("dict[str, object]", event) if isinstance(event, dict) else {}
    workflow_change = bool(data.get("workflow_change", False))
    protected = str(data.get("protected_path_category", "none"))
    action = str(data.get("proposed_action", "metadata_read"))
    if workflow_change:
        action = "workflow_change"
    elif protected not in ("none", ""):
        action = "protected_path_write"
    return GithubAdmissionRequest(
        installation_category=str(data.get("installation_category", "unknown")),
        org_hash=str(data.get("org_hash", "")),
        repo_hash=str(data.get("repo_hash", "")),
        pr_hash=str(data.get("pr_hash", "")),
        commit_hash=str(data.get("commit_hash", "")),
        actor_category=str(data.get("actor_category", "unknown")),
        agent_vendor_category=str(data.get("agent_vendor_category", "unknown")),
        event_category=str(data.get("event_category", "unknown")),
        proposed_action=action,
        protected_path_category=protected,
        workflow_change=workflow_change,
        merge_intent=bool(data.get("merge_intent", False)),
        existing_check_state=str(data.get("existing_check_state", "none")),
        attribution_confidence=str(data.get("attribution_confidence", "medium")),
    )


@dataclass(frozen=True, slots=True)
class GithubDecision:
    decision: str
    action_profile: str
    reason_codes: tuple[str, ...]
    check_conclusion: str
    receipt_hash: str = ""
    details: dict[str, object] = field(default_factory=dict[str, object])

    def check_run_preview(self) -> dict[str, object]:
        """A source-free GitHub Check Run preview (no repo names, URLs, or raw payload)."""
        return {
            "schema_version": "1.0",
            "surface": "github",
            "conclusion": self.check_conclusion,
            "decision": self.decision,
            "action_profile": self.action_profile,
            "reason_code_summary": list(self.reason_codes),
            "receipt_hash": self.receipt_hash,
            "next_action": _next_action(self.decision),
            "verify_instructions": "verify the Decision Receipt offline with codetrials-verify",
            "published": False,
            "dry_run": True,
            "label": "local_demo",
        }


def evaluate_github(
    request: GithubAdmissionRequest,
    *,
    passport_envelope: object,
    bundle: TrustBundle,
    policy: RelyingPartyPolicyV2,
    authority: DelegatedAuthority,
    manifest: object,
    issuer_id: str,
    key_id: str,
    now: str = "2026-08-01T12:05:00Z",
    revocations: RevocationStore | None = None,
) -> GithubDecision:
    """Evaluate a GitHub action. Unknown/hybrid authorship can require approval; fails closed."""
    profile = request.action_profile()
    admission_request = AdmissionRequestV2(
        request_id="gh-req", audience=policy.audience, action_category=request.event_category,
        action_profile=profile, resource_category="repository",
        resource_category_hash=request.resource_hash(), issuer_id=issuer_id, key_id=key_id)
    decision = admission_v2.evaluate_admission(
        admission_request, passport_envelope=passport_envelope, bundle=bundle, policy=policy,
        authority=authority, manifest=manifest, now=now, revocations=revocations)

    result_decision = decision.decision
    reason_codes = list(decision.reason_codes)
    # Unknown or hybrid authorship never silently passes: escalate an admit to approval.
    if result_decision == "admit" and request.actor_category in ("unknown", "hybrid"):
        result_decision = "approval_required"
        reason_codes.append("EXCHANGE_APPROVAL_REQUIRED")

    receipt_hash = hash_obj(decision.to_public_dict())
    return GithubDecision(
        decision=result_decision, action_profile=profile,
        reason_codes=tuple(dict.fromkeys(reason_codes)),
        check_conclusion=_CHECK_CONCLUSION.get(result_decision, "failure"),
        receipt_hash=receipt_hash)


def needs_reevaluation(triggers: object) -> bool:
    """Whether any re-evaluation trigger fired (a stale success must be recomputed)."""
    if not isinstance(triggers, (list, tuple, set)):
        return False
    fired = {str(t) for t in cast("Iterable[object]", triggers)}
    return bool(fired & set(REEVALUATION_TRIGGERS))


def _next_action(decision: str) -> str:
    return {
        "admit": "no action required; permit issued",
        "approval_required": "request human approval before proceeding",
        "refuse": "action blocked; do not merge",
        "insufficient_evidence": "refresh assurance evidence and re-request",
    }.get(decision, "action blocked")
