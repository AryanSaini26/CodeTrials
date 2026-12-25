"""Enterprise Evidence Router (v3.9).

Routes source-free, proof-backed agentic risk findings from the existing CodeTrials subsystems
(Control Tower, Exposure, Identity, MCP Trust, Change Assurance, Live GitHub/CI, Gateway, ADR, Trust
Center) into enterprise security and engineering workflows. It normalizes findings into OCSF/ECS
events, previews destination-specific alerts/tickets/events (Slack, Jira, Linear, GitHub, PagerDuty,
Splunk, Elastic, Datadog, generic webhook), validates privacy, and signs an export proof.

CodeTrials is the source-free evidence router for AI coding-agent risk. It is not a SIEM, SOAR,
ticketing system, standalone ChatOps product, hosted SaaS, IAM/SSO/PAM, or scanner, and it never
sends a real event, opens a real ticket, makes a live external call in tests, or auto-remediates.
Public artifacts carry categories, buckets, hashes, reason codes, and signatures only.
"""

from __future__ import annotations
