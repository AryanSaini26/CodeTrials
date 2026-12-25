"""Credential and data-flow detections (Phase 15).

Reuses Gateway DLP and credential-lease telemetry surfaced as session signals.
"""

from __future__ import annotations

from codetrials.adr.detectors.base import DetectionRule, rule

CREDENTIAL_SPECS: tuple[DetectionRule, ...] = (
    rule("credential_scope_escape", "credential_scope_escape", "critical",
         ("credential_scope_escape",),
         ("revoke_credential", "open_incident"), confidence="high"),
    rule("credential_reuse_after_revoke", "credential_reuse_after_revoke", "critical",
         ("credential_reuse_after_revoke",),
         ("revoke_credential", "suspend_agent", "open_incident"), confidence="high"),
    rule("secret_like_data_access", "secret_like_data_access", "medium",
         ("secret_like_data_access",),
         ("watch_session", "collect_more_evidence"), confidence="medium"),
    rule("secret_to_network_flow", "secret_to_network_flow", "critical",
         ("secret_to_network_flow",),
         ("block_tool_call", "revoke_credential", "open_incident"), confidence="high"),
    rule("credential_like_to_network_flow", "secret_to_network_flow", "critical",
         ("credential_like_to_network_flow",),
         ("block_tool_call", "revoke_credential", "open_incident"), confidence="high"),
    rule("customer_to_public_flow", "customer_to_public_flow", "critical",
         ("customer_to_public_flow",),
         ("block_tool_call", "open_incident"), confidence="high"),
    rule("payment_sensitive_to_unapproved_tool", "customer_to_public_flow", "critical",
         ("payment_sensitive_unapproved_tool",),
         ("block_tool_call", "require_approval", "open_incident"), confidence="medium"),
    rule("auth_sensitive_to_untrusted_agent", "secret_like_data_access", "high",
         ("auth_sensitive_untrusted_agent",),
         ("require_approval", "suspend_agent"), confidence="medium"),
    rule("unknown_sensitive_to_external_tool", "secret_like_data_access", "high",
         ("unknown_sensitive_external_tool",),
         ("require_approval", "collect_more_evidence"), confidence="low"),
)
