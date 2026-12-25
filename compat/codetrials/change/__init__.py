"""CodeTrials Agentic Change Assurance (v3.3).

A source-free assurance layer for AI-agent-authored software changes. This is **not** a SAST/SCA/
secrets/dependency scanner and does not replace Snyk, SonarQube, Semgrep, GitHub Code Scanning,
CodeQL, or Dependabot. It sits *above* those tools: it ingests their status as evidence, links agent
/session/tool/MCP/CI context and ADR/Trust/Gateway evidence, analyzes co-active agent change risk,
evaluates an assurance policy, and produces a signed change assurance proof.

Public artifacts carry only categories, buckets, hashes, reason codes, and signatures — never source
code, raw diffs, prompts, logs, file paths, repo names, URLs, secrets, or emails. No fabricated
customers, revenue, production usage, compliance, or scanner results.
"""

from __future__ import annotations

from codetrials.change.api import create_change_api, register_change_api

__all__ = ["create_change_api", "register_change_api"]
