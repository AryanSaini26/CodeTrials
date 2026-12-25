"""MCP and tool detections (Phase 14).

Reuses Gateway, Skillchain, and MCP integration telemetry surfaced as session signals.
"""

from __future__ import annotations

from codetrials.adr.detectors.base import DetectionRule, rule

MCP_SPECS: tuple[DetectionRule, ...] = (
    rule("unattested_mcp_tool", "mcp_unattested_tool", "high", ("unattested_mcp_tool",),
         ("quarantine_tool", "require_approval"), confidence="high"),
    rule("unsigned_tool", "mcp_unsigned_tool", "high", ("unsigned_tool",),
         ("quarantine_tool", "create_skillchain_advisory"), confidence="high"),
    rule("tool_poisoning_metadata", "mcp_tool_poisoning", "critical", ("tool_poisoning_metadata",),
         ("quarantine_tool", "quarantine_server", "open_incident"), confidence="high"),
    rule("tool_impersonation", "mcp_tool_impersonation", "critical", ("tool_impersonation",),
         ("quarantine_tool", "open_incident"), confidence="medium"),
    rule("overbroad_capability", "mcp_unattested_tool", "medium", ("overbroad_capability",),
         ("require_approval", "warn_owner"), confidence="low"),
    rule("tool_capability_change", "mcp_tool_poisoning", "high", ("tool_capability_change",),
         ("quarantine_tool", "require_approval"), confidence="medium"),
    rule("network_tool_receives_sensitive_data", "mcp_secret_exfiltration_attempt", "critical",
         ("network_tool_sensitive_data",),
         ("block_tool_call", "quarantine_tool", "open_incident"), confidence="high"),
    rule("quarantined_tool_reused", "mcp_tool_poisoning", "critical", ("quarantined_tool_reused",),
         ("block_tool_call", "kill_session", "open_incident"), confidence="high"),
)
