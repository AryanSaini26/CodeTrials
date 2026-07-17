"""Source-free subject identifiers for assurance events (v4.4, Trial 010).

An event's subject is described only by non-reversible hashes and category references — a subject
agent hash, a passport-id hash, an Agent Card hash, a vendor issuer *category* reference, a
tenant-scoped subject hash, an action-permit hash, and a session/admission hash. A reversible
identifier (name, email, repo, URL, token) must never appear in a public artifact.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast


@dataclass(frozen=True, slots=True)
class SignalSubject:
    subject_agent_hash: str
    issuer_reference: str  # vendor issuer *category* or id hash, never a URL
    passport_id_hash: str = ""
    agent_card_hash: str = ""
    tenant_scoped_subject_hash: str = ""
    action_permit_hash: str = ""
    session_hash: str = ""

    def to_public_dict(self) -> dict[str, object]:
        fields = {
            "subject_agent_hash": self.subject_agent_hash,
            "issuer_reference": self.issuer_reference,
            "passport_id_hash": self.passport_id_hash,
            "agent_card_hash": self.agent_card_hash,
            "tenant_scoped_subject_hash": self.tenant_scoped_subject_hash,
            "action_permit_hash": self.action_permit_hash,
            "session_hash": self.session_hash,
        }
        return {k: v for k, v in fields.items() if v}

    def matches(self, other: SignalSubject) -> bool:
        """Whether two subjects refer to the same agent (subject + issuer must agree)."""
        return (self.subject_agent_hash == other.subject_agent_hash
                and self.issuer_reference == other.issuer_reference)


def parse_subject(payload: object) -> SignalSubject:
    data = cast("dict[str, object]", payload) if isinstance(payload, dict) else {}
    return SignalSubject(
        subject_agent_hash=str(data.get("subject_agent_hash", "")),
        issuer_reference=str(data.get("issuer_reference", "")),
        passport_id_hash=str(data.get("passport_id_hash", "")),
        agent_card_hash=str(data.get("agent_card_hash", "")),
        tenant_scoped_subject_hash=str(data.get("tenant_scoped_subject_hash", "")),
        action_permit_hash=str(data.get("action_permit_hash", "")),
        session_hash=str(data.get("session_hash", "")),
    )
