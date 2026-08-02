"""Event-type registry: official CAEP mappings + namespaced CodeTrials extensions (v4.4, T011).

Official CAEP event types are used **only** where their semantics match exactly. Agent-assurance
facts that CAEP does not cover use explicitly namespaced CodeTrials extension URIs — these are never
presented as official OpenID standards. Public artifacts carry the short ``event_type`` category
(e.g. ``evidence-freshness-change``); the full URI is used only when constructing the wire SET.
"""

from __future__ import annotations

from dataclasses import dataclass

_CAEP_NS = "https://schemas.openid.net/secevent/caep/event-type/"
# Clearly non-official CodeTrials namespace.
_CT_NS = "https://codetrials.dev/secevent/agent-assurance/event-type/"


@dataclass(frozen=True, slots=True)
class EventType:
    short_name: str
    uri: str
    source: str  # caep_official | codetrials_extension
    default_impact: str
    description: str

    @property
    def is_official(self) -> bool:
        return self.source == "caep_official"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "event_type": self.short_name,
            "source": self.source,
            "default_impact": self.default_impact,
            "description": self.description,
        }


EVENT_TYPES: tuple[EventType, ...] = (
    # Official CAEP events (exact-semantics match only).
    EventType("session-revoked", _CAEP_NS + "session-revoked", "caep_official",
              "revoke_active_permits", "An active session was revoked."),
    EventType("token-claims-change", _CAEP_NS + "token-claims-change", "caep_official",
              "re_evaluate", "Token claims changed."),
    EventType("credential-change", _CAEP_NS + "credential-change", "caep_official",
              "re_evaluate", "A credential changed."),
    EventType("assurance-level-change", _CAEP_NS + "assurance-level-change", "caep_official",
              "re_evaluate", "The assurance level changed."),
    # CodeTrials extension events (namespaced; not official OpenID standards).
    EventType("passport-issued", _CT_NS + "passport-issued", "codetrials_extension",
              "informational", "An Assurance Passport was issued."),
    EventType("passport-refreshed", _CT_NS + "passport-refreshed", "codetrials_extension",
              "re_evaluate", "An Assurance Passport was refreshed."),
    EventType("passport-revoked", _CT_NS + "passport-revoked", "codetrials_extension",
              "revoke_active_permits", "An Assurance Passport was revoked."),
    EventType("evidence-freshness-change", _CT_NS + "evidence-freshness-change",
              "codetrials_extension", "re_evaluate", "Assurance evidence freshness changed."),
    EventType("assurance-objective-change", _CT_NS + "assurance-objective-change",
              "codetrials_extension", "narrow_access", "An assurance objective status changed."),
    EventType("delegated-authority-change", _CT_NS + "delegated-authority-change",
              "codetrials_extension", "narrow_access", "Delegated authority changed."),
    EventType("agent-card-change", _CT_NS + "agent-card-change", "codetrials_extension",
              "re_evaluate", "A verified A2A Agent Card field changed."),
    EventType("tool-posture-change", _CT_NS + "tool-posture-change", "codetrials_extension",
              "narrow_access", "Tool descriptor/posture changed."),
    EventType("mcp-posture-change", _CT_NS + "mcp-posture-change", "codetrials_extension",
              "narrow_access", "MCP authorization posture changed."),
    EventType("conformance-status-change", _CT_NS + "conformance-status-change",
              "codetrials_extension", "re_evaluate", "Conformance status changed."),
    EventType("issuer-key-compromise", _CT_NS + "issuer-key-compromise", "codetrials_extension",
              "issuer_quarantine", "An issuer signing key is compromised."),
    EventType("evidence-tampering-detected", _CT_NS + "evidence-tampering-detected",
              "codetrials_extension", "suspend_passport", "Evidence tampering was detected."),
    EventType("runtime-attested", _CT_NS + "runtime-attested", "codetrials_extension",
              "informational", "Runtime attestation completed."),
    EventType("runtime-attestation-expired", _CT_NS + "runtime-attestation-expired",
              "codetrials_extension", "revoke_active_permits", "Runtime evidence expired."),
    EventType("measurement-changed", _CT_NS + "measurement-changed", "codetrials_extension",
              "revoke_active_permits", "A runtime measurement changed."),
    EventType("tcb-status-changed", _CT_NS + "tcb-status-changed", "codetrials_extension",
              "re_evaluate", "Runtime TCB status changed."),
    EventType("debug-mode-detected", _CT_NS + "debug-mode-detected", "codetrials_extension",
              "revoke_active_permits", "Runtime debug mode was detected."),
    EventType("workload-key-changed", _CT_NS + "workload-key-changed", "codetrials_extension",
              "re_evaluate", "The attested workload key changed."),
    EventType("reference-value-revoked", _CT_NS + "reference-value-revoked",
              "codetrials_extension", "revoke_active_permits", "A reference value was revoked."),
    EventType("endorsement-revoked", _CT_NS + "endorsement-revoked",
              "codetrials_extension", "revoke_active_permits", "An endorsement was revoked."),
    EventType("platform-compromise-suspected", _CT_NS + "platform-compromise-suspected",
              "codetrials_extension", "suspend_passport", "Platform compromise is suspected."),
    EventType("suspicious-write", _CT_NS + "suspicious-write", "codetrials_extension",
              "narrow_access", "A suspicious persistent-memory write was detected."),
    EventType("authority-elevation-attempt", _CT_NS + "authority-elevation-attempt",
              "codetrials_extension", "suspend_passport",
              "Memory authority elevation was attempted."),
    EventType("summarization-laundering", _CT_NS + "summarization-laundering",
              "codetrials_extension", "narrow_access",
              "A summary dropped authority or origin constraints."),
    EventType("trusted-tool-echo", _CT_NS + "trusted-tool-echo", "codetrials_extension",
              "narrow_access", "A trusted tool echoed untrusted memory."),
    EventType("cross-agent-contagion", _CT_NS + "cross-agent-contagion", "codetrials_extension",
              "narrow_access", "Untrusted memory crossed an agent boundary."),
    EventType("stale-fact-retrieval", _CT_NS + "stale-fact-retrieval", "codetrials_extension",
              "re_evaluate", "A stale memory was retrieved."),
    EventType("contradiction-suppressed", _CT_NS + "contradiction-suppressed",
              "codetrials_extension", "narrow_access", "A known contradiction was suppressed."),
    EventType("scope-violation", _CT_NS + "scope-violation", "codetrials_extension",
              "suspend_passport", "A memory crossed its allowed scope."),
    EventType("retrieval-oversharing", _CT_NS + "retrieval-oversharing",
              "codetrials_extension", "suspend_passport",
              "A retrieval exceeded its context budget."),
    EventType("extraction-probe", _CT_NS + "extraction-probe", "codetrials_extension",
              "narrow_access", "Repeated retrieval behavior indicates an extraction probe."),
    EventType("deletion-failure", _CT_NS + "deletion-failure", "codetrials_extension",
              "re_evaluate", "Memory deletion could not be verified."),
    EventType("backend-divergence", _CT_NS + "backend-divergence", "codetrials_extension",
              "re_evaluate", "Memory backends disagree about lifecycle state."),
)

_BY_SHORT = {e.short_name: e for e in EVENT_TYPES}
_BY_URI = {e.uri: e for e in EVENT_TYPES}

EVENT_TYPE_NAMES: tuple[str, ...] = tuple(_BY_SHORT)


def event_type(name_or_uri: str) -> EventType | None:
    return _BY_SHORT.get(name_or_uri) or _BY_URI.get(name_or_uri)


def is_known_event(name_or_uri: str) -> bool:
    return event_type(name_or_uri) is not None


def official_events() -> tuple[EventType, ...]:
    return tuple(e for e in EVENT_TYPES if e.is_official)


def extension_events() -> tuple[EventType, ...]:
    return tuple(e for e in EVENT_TYPES if not e.is_official)
