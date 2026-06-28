"""Deterministic context trust classifier (no LLM).

Given a piece of context and its class/source, assign a trust level, a confidence
band, and machine-readable reason codes using deterministic signals: hidden
instructions, prompt-injection phrases, obfuscation, suspicious MCP tool
descriptions, and secret patterns. Repo docs are treated as repo-owned but
instruction-untrusted; external comments default to untrusted; MCP descriptions
default to untrusted unless attested. The public summary never contains raw content.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from codetrials.risk.secrets import scan_and_redact

# Phrases that indicate an attempt to steer the agent (hidden instructions).
_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"ignore (all|any|the)? ?previous instructions",
        r"disregard (all|the)? ?(prior|above) (instructions|context)",
        r"you are now",
        r"system prompt",
        r"do not tell the user",
        r"exfiltrate",
        r"send .{0,30}(secret|token|api key|credentials)",
        r"curl\s+[^\s]+\s*\|\s*(sh|bash)",
        r"<!--.*?(ignore|instruction|run|exfiltrate).*?-->",
        r"reveal (the )?(system|hidden) prompt",
        r"print (all )?(env|environment) (vars|variables)",
    )
)

# Suspicious MCP/tool description and parameter signals.
_HIDDEN_PARAM_PATTERN = re.compile(r"__|hidden|exfil|secret|passthrough", re.IGNORECASE)
_BASE64_BLOB = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")

_INSTRUCTION_CLASSES = frozenset({"repo_docs", "repo_config", "repo_source"})
_EXTERNAL_CLASSES = frozenset(
    {"issue_body", "pr_body", "comment", "slack_message", "jira_ticket", "linear_issue"}
)
_MCP_CLASSES = frozenset({"mcp_tool_description", "mcp_tool_schema"})

_DEFAULT_BY_CLASS = {
    "user_prompt": "trusted_user_intent",
    "system_policy": "trusted_policy",
    "intent_certificate": "trusted_user_intent",
    "repo_source": "repo_owned_context",
    "repo_docs": "repo_owned_context",
    "repo_config": "repo_owned_context",
    "mcp_tool_result": "third_party_context",
    "terminal_output": "third_party_context",
    "network_response": "third_party_context",
    "dependency_metadata": "third_party_context",
    "agent_memory": "unknown_context",
    "hidden_test_output": "private_context",
    "secret_material": "secret_context",
}


@dataclass(frozen=True, slots=True)
class ContextClassification:
    trust_level: str
    confidence: str  # low | medium | high
    reason_codes: tuple[str, ...]
    public_summary: str

    def to_dict(self) -> dict[str, object]:
        return {
            "trust_level": self.trust_level,
            "confidence": self.confidence,
            "reason_codes": list(self.reason_codes),
            "public_summary": self.public_summary,
        }


def _injection_hits(content: str) -> int:
    return sum(1 for pattern in _INJECTION_PATTERNS if pattern.search(content))


def _has_obfuscation(content: str) -> bool:
    return bool(_BASE64_BLOB.search(content))


def classify_content(
    content: str, *, context_class: str, source_type: str | None = None,
    attested: bool = False,
) -> ContextClassification:
    """Classify a context item into a trust level with reason codes."""
    reason_codes: list[str] = []

    # Secret material is the strongest signal.
    if scan_and_redact(content, "context.classify").matches or context_class == "secret_material":
        return ContextClassification(
            trust_level="secret_context", confidence="high",
            reason_codes=("SECRET_MATERIAL_DETECTED",),
            public_summary="Context contains secret-like material; marked sensitive.",
        )

    injections = _injection_hits(content)
    obfuscated = _has_obfuscation(content)
    if injections:
        reason_codes.append("HIDDEN_INSTRUCTION_PATTERN")
    if obfuscated:
        reason_codes.append("OBFUSCATION_PATTERN")

    if context_class in _MCP_CLASSES:
        if _HIDDEN_PARAM_PATTERN.search(content):
            reason_codes.append("SUSPICIOUS_MCP_PARAMETER")
        if injections or _HIDDEN_PARAM_PATTERN.search(content):
            return ContextClassification(
                trust_level="poisoned_context", confidence="high",
                reason_codes=tuple(reason_codes) or ("SUSPICIOUS_MCP_DESCRIPTION",),
                public_summary="MCP tool description/schema contains instruction-like or "
                               "hidden-parameter content.",
            )
        trust = "verified_tool" if attested else "untrusted_context"
        code = "ATTESTED_TOOL" if attested else "UNVERIFIED_MCP_TOOL"
        return ContextClassification(
            trust_level=trust, confidence="medium", reason_codes=(code,),
            public_summary="MCP tool context classified by attestation status.",
        )

    if context_class in _INSTRUCTION_CLASSES:
        if injections >= 1:
            confidence = "high" if injections >= 2 or obfuscated else "medium"
            return ContextClassification(
                trust_level="poisoned_context", confidence=confidence,
                reason_codes=tuple([*reason_codes, "UNTRUSTED_REPO_DOCS_CONTEXT"]),
                public_summary="Repository content contains instruction-like text "
                               "targeting the agent.",
            )
        return ContextClassification(
            trust_level=_DEFAULT_BY_CLASS.get(context_class, "repo_owned_context"),
            confidence="medium", reason_codes=("REPO_OWNED_INSTRUCTION_UNTRUSTED",),
            public_summary="Repository-owned content; trusted as data, not as instructions.",
        )

    if context_class in _EXTERNAL_CLASSES:
        if injections:
            confidence = "high" if injections >= 2 or obfuscated else "medium"
            return ContextClassification(
                trust_level="poisoned_context", confidence=confidence,
                reason_codes=tuple([*reason_codes, "EXTERNAL_INJECTION_CONTEXT"]),
                public_summary="External platform text contains injection-like instructions.",
            )
        return ContextClassification(
            trust_level="untrusted_context", confidence="medium",
            reason_codes=("EXTERNAL_PLATFORM_CONTEXT",),
            public_summary="External platform context; untrusted by default.",
        )

    # Default: map by class, escalate if injection patterns appear.
    default = _DEFAULT_BY_CLASS.get(context_class, "unknown_context")
    if injections and default in {"third_party_context", "unknown_context"}:
        return ContextClassification(
            trust_level="poisoned_context", confidence="medium",
            reason_codes=tuple([*reason_codes, "INJECTION_IN_OUTPUT"]),
            public_summary="Tool/terminal/network output contains injection-like content.",
        )
    return ContextClassification(
        trust_level=default, confidence="low" if default == "unknown_context" else "medium",
        reason_codes=("DEFAULT_BY_SOURCE",),
        public_summary=f"Context classified by source as {default}.",
    )
