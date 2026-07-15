"""Integration capability registry (Phase 6).

A registry of destination *capabilities and constraints* — never real destinations. Each profile
declares which artifact kinds it supports, whether it is preview-only, whether a live export
requires confirmation, and the **names** of the environment variables an operator would need to wire
up a live transport (never the values). Profiles carry no channel IDs, project keys, service IDs,
tokens, or URLs.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.reasons import DESTINATION_PROFILES, category_for_destination


@dataclass(frozen=True, slots=True)
class DestinationProfile:
    name: str
    category: str
    supports_alerts: bool = False
    supports_tickets: bool = False
    supports_incidents: bool = False
    supports_checks: bool = False
    supports_comments: bool = False
    supports_evidence_links: bool = True
    supports_proof_hashes: bool = True
    supports_payload_hash: bool = True
    supports_source_free_summary: bool = True
    supports_live_export: bool = False
    preview_only: bool = True
    confirm_required: bool = True
    required_secret_env_names: tuple[str, ...] = ()
    forbidden_fields: tuple[str, ...] = (
        "source_code", "raw_diff", "prompt", "completion", "url", "email", "token", "secret")

    def to_public_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "destination_category": self.category,
            "supports_alerts": self.supports_alerts,
            "supports_tickets": self.supports_tickets,
            "supports_incidents": self.supports_incidents,
            "supports_checks": self.supports_checks,
            "supports_comments": self.supports_comments,
            "supports_evidence_links": self.supports_evidence_links,
            "supports_proof_hashes": self.supports_proof_hashes,
            "supports_payload_hash": self.supports_payload_hash,
            "supports_source_free_summary": self.supports_source_free_summary,
            "supports_live_export": self.supports_live_export,
            "preview_only": self.preview_only,
            "confirm_required": self.confirm_required,
            "required_secret_env_names": list(self.required_secret_env_names),
            "forbidden_fields": list(self.forbidden_fields),
        }


def _profile(
    name: str,
    *,
    supports_alerts: bool = False,
    supports_tickets: bool = False,
    supports_incidents: bool = False,
    supports_checks: bool = False,
    supports_comments: bool = False,
    confirm_required: bool = True,
    required_secret_env_names: tuple[str, ...] = (),
) -> DestinationProfile:
    return DestinationProfile(
        name=name,
        category=category_for_destination(name),
        supports_alerts=supports_alerts,
        supports_tickets=supports_tickets,
        supports_incidents=supports_incidents,
        supports_checks=supports_checks,
        supports_comments=supports_comments,
        confirm_required=confirm_required,
        required_secret_env_names=required_secret_env_names,
    )


_PROFILES: dict[str, DestinationProfile] = {
    "slack-security": _profile(
        "slack-security", supports_alerts=True, supports_comments=True,
        required_secret_env_names=("CODETRIALS_SLACK_BOT_TOKEN",)),
    "slack-platform": _profile(
        "slack-platform", supports_alerts=True, supports_comments=True,
        required_secret_env_names=("CODETRIALS_SLACK_BOT_TOKEN",)),
    "jira-security": _profile(
        "jira-security", supports_tickets=True,
        required_secret_env_names=("CODETRIALS_JIRA_API_TOKEN", "CODETRIALS_JIRA_BASE_ENV")),
    "jira-engineering": _profile(
        "jira-engineering", supports_tickets=True,
        required_secret_env_names=("CODETRIALS_JIRA_API_TOKEN", "CODETRIALS_JIRA_BASE_ENV")),
    "linear-engineering": _profile(
        "linear-engineering", supports_tickets=True,
        required_secret_env_names=("CODETRIALS_LINEAR_API_KEY_ENV",)),
    "github-issue": _profile(
        "github-issue", supports_tickets=True,
        required_secret_env_names=("CODETRIALS_GITHUB_TOKEN_ENV",)),
    "github-pr-comment": _profile(
        "github-pr-comment", supports_comments=True,
        required_secret_env_names=("CODETRIALS_GITHUB_TOKEN_ENV",)),
    "github-check": _profile(
        "github-check", supports_checks=True,
        required_secret_env_names=("CODETRIALS_GITHUB_TOKEN_ENV",)),
    "pagerduty-security": _profile(
        "pagerduty-security", supports_incidents=True, supports_alerts=True,
        required_secret_env_names=("CODETRIALS_PAGERDUTY_ROUTING_KEY_ENV",)),
    "splunk-hec": _profile(
        "splunk-hec", supports_alerts=True,
        required_secret_env_names=("CODETRIALS_SPLUNK_HEC_TOKEN_ENV", "CODETRIALS_SPLUNK_URL_ENV")),
    "elastic-ecs": _profile(
        "elastic-ecs", supports_alerts=True,
        required_secret_env_names=("CODETRIALS_ELASTIC_API_KEY_ENV", "CODETRIALS_ELASTIC_URL_ENV")),
    "datadog-event": _profile(
        "datadog-event", supports_alerts=True,
        required_secret_env_names=("CODETRIALS_DATADOG_API_KEY_ENV",)),
    "generic-webhook": _profile(
        "generic-webhook", supports_alerts=True,
        required_secret_env_names=("CODETRIALS_WEBHOOK_URL_ENV",)),
    "security-review-package": _profile(
        "security-review-package", supports_tickets=True, confirm_required=False),
}


def list_profiles() -> list[str]:
    return list(DESTINATION_PROFILES)


def get_profile(name: str) -> DestinationProfile | None:
    return _PROFILES.get(name)


def show_profile(name: str) -> dict[str, object] | None:
    profile = _PROFILES.get(name)
    return profile.to_public_dict() if profile else None


def validate_profile(name: str) -> dict[str, object]:
    """Validate a destination profile: it exists, is source-free, and stores env names only."""
    errors: list[str] = []
    profile = _PROFILES.get(name)
    if profile is None:
        return {"valid": False, "profile": name, "errors": ["unknown profile"],
                "reason_code": "ROUTER_PROFILE_INVALID"}
    public = profile.to_public_dict()
    if profile.supports_live_export and not profile.confirm_required:
        errors.append("live export must be confirm-gated")
    for env_name in profile.required_secret_env_names:
        if "=" in env_name or "://" in env_name or env_name != env_name.strip():
            errors.append(f"secret env name looks like a value: {env_name}")
    forbidden = find_forbidden_keys(public)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok,
        "profile": name,
        "destination_category": profile.category,
        "required_secret_env_names": list(profile.required_secret_env_names),
        "errors": errors,
        "reason_code": "ROUTER_PROFILE_VALID" if ok else "ROUTER_PROFILE_INVALID",
    }


def export_registry() -> dict[str, object]:
    """Export the full capability registry (source-free)."""
    return {
        "schema_version": "1.0",
        "label": "local_demo",
        "profiles": [profile.to_public_dict() for profile in _PROFILES.values()],
        "profile_count": len(_PROFILES),
        "reason_codes": ["ROUTER_PROFILE_VALID"],
        "limitations": [
            "registry_declares_capabilities_and_env_variable_names_only",
            "no_channel_ids_project_keys_service_ids_tokens_or_urls",
        ],
    }


def explain_profile(name: str) -> str:
    profile = _PROFILES.get(name)
    if profile is None:
        return f"Profile {name}: unknown."
    caps: list[str] = []
    if profile.supports_alerts:
        caps.append("alerts")
    if profile.supports_tickets:
        caps.append("tickets")
    if profile.supports_incidents:
        caps.append("incidents")
    if profile.supports_checks:
        caps.append("checks")
    if profile.supports_comments:
        caps.append("comments")
    return (
        f"Profile {name} [{profile.category}]: supports {', '.join(caps) or 'summary'}; "
        f"preview_only={profile.preview_only}, confirm_required={profile.confirm_required}. "
        "Env variable names only — no destinations, tokens, or URLs."
    )
