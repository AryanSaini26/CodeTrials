"""CodeTrials Agent Identity & Authorization Fabric (v3.6).

A source-free identity, delegation, authorization, access-review, and revocation layer for AI coding
agents. It proves which agents exist, who delegated authority to them, what they may do, which
MCP/GitHub/CI/tool scopes they hold, whether that authority is still valid, whether access should be
revoked, and whether the full authorization chain is verifiable.

This is **not** an IAM/SSO/PAM provider and does not replace Okta, Microsoft Entra, HashiCorp
Vault, Delinea, CyberArk, or cloud IAM. It is the source-free authorization *evidence* layer for AI
coding agents — it links agent identity, delegation, task scope, MCP/tool access, GitHub/CI
authority, change assurance, MCP trust, Gateway decisions, Trust Center evidence, and signed proofs.

Public artifacts carry only categories, buckets, hashes, reason codes, and signatures — never real
names, emails, usernames, org/repo names, URLs, secrets, tokens, prompts, logs, raw traces, tool
outputs, source code, diffs, or file paths. No fabricated customers, revenue, production, or
compliance claims. Access changes and revocation are dry-run/confirm-gated and never executed live
in tests.
"""

from __future__ import annotations
