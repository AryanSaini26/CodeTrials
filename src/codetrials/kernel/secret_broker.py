"""Secret broker: detect and deny access to secrets; redact secret-like output.

Environment variables and secret-like files are deny-by-default. Command output, network
payloads, and artifacts are scanned and redacted before they leave the cell. Detection uses
pattern matching over a known set of secret shapes (cloud keys, VCS tokens, model-provider
keys, JWTs, database URLs, private keys). All test material uses *fake* secrets only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.kernel.model import ExecutionSecretEvent
from codetrials.kernel.store import load_artifact

# Detection patterns -> secret class. Patterns match shapes, not specific values.
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("cloud_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("cloud_key", re.compile(r"aws_secret_access_key\s*=\s*\S+", re.IGNORECASE)),
    ("api_token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("api_token", re.compile(r"sk-(?:ant-)?[A-Za-z0-9_-]{20,}")),
    ("api_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("database_url", re.compile(r"(?:postgres|mysql|mongodb)(?:\+\w+)?://\S+:\S+@\S+")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
)

REDACTION = "[REDACTED-SECRET]"


@dataclass(frozen=True, slots=True)
class SecretMatch:
    secret_class: str
    span: tuple[int, int]


def detect_secrets(text: str) -> list[SecretMatch]:
    matches: list[SecretMatch] = []
    for secret_class, pattern in _PATTERNS:
        for found in pattern.finditer(text):
            matches.append(SecretMatch(secret_class, found.span()))
    return matches


def contains_secret(text: str) -> bool:
    return bool(detect_secrets(text))


def redact(text: str) -> str:
    redacted = text
    for _, pattern in _PATTERNS:
        redacted = pattern.sub(REDACTION, redacted)
    return redacted


def fake_secret_corpus() -> dict[str, str]:
    """Fake secrets for tests only — none of these are real or valid."""
    return {
        "cloud_key": "AKIAIOSFODNN7EXAMPLE",
        "aws_secret": "aws_secret_access_key=wJalrXUtnFEMI0000EXAMPLEKEY",
        "github_token": "ghp_0123456789abcdefghijklmnopqrstuvwxyz",
        "openai_key": "sk-abcdefghijklmnopqrstuvwxyz0123456789ABCD",
        "anthropic_key": "sk-ant-abcdefghijklmnopqrstuvwxyz0123456789",
        "slack_token": "xoxb-1111111111-2222222222-aaaaaaaaaaaaaaaaaaaaaaaa",
        "jwt": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcDEF123456789xyz",
        "database_url": "postgres://user:hunter2@db.example.internal:5432/app",
        "private_key": (
            "-----BEGIN RSA PRIVATE KEY-----\nMIIFAKEKEYDATA\n-----END RSA PRIVATE KEY-----"
        ),
    }


def load_secret_events(repo_root: Path, cell_id: str) -> list[ExecutionSecretEvent]:
    payload = load_artifact(repo_root, cell_id, "secret-events.json")
    events: list[ExecutionSecretEvent] = []
    if not isinstance(payload, list):
        return events
    for item in cast("list[dict[str, object]]", payload):
        events.append(
            ExecutionSecretEvent(
                event_id=str(item["event_id"]), cell_id=str(item["cell_id"]),
                secret_class=str(item["secret_class"]), source_hash=str(item["source_hash"]),
                decision=str(item["decision"]),
                reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
                timestamp=str(item["timestamp"]),
            )
        )
    return events


@dataclass(frozen=True, slots=True)
class SecretReport:
    cell_id: str
    total: int
    by_class: dict[str, int]
    blocked: int
    events: tuple[ExecutionSecretEvent, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "cell_id": self.cell_id,
            "total": self.total,
            "by_class": self.by_class,
            "blocked": self.blocked,
            "events": [e.to_dict() for e in self.events],
        }


def build_secret_report(repo_root: Path, cell_id: str) -> SecretReport:
    events = load_secret_events(repo_root, cell_id)
    by_class: dict[str, int] = {}
    for event in events:
        by_class[event.secret_class] = by_class.get(event.secret_class, 0) + 1
    return SecretReport(
        cell_id=cell_id, total=len(events), by_class=by_class,
        blocked=sum(1 for e in events if e.decision == "block"), events=tuple(events),
    )


def scan_text(text: str) -> dict[str, object]:
    """Scan arbitrary text for secret-like content; report classes, never raw values."""
    matches = detect_secrets(text)
    by_class: dict[str, int] = {}
    for match in matches:
        by_class[match.secret_class] = by_class.get(match.secret_class, 0) + 1
    return {"found": len(matches), "by_class": by_class, "redacted_preview": redact(text)[:200]}


def explain_secret_event(repo_root: Path, cell_id: str, event_id: str) -> str | None:
    for event in load_secret_events(repo_root, cell_id):
        if event.event_id == event_id:
            return (
                f"Secret event {event.event_id}: a '{event.secret_class}' was accessed and "
                f"{event.decision}ed. The value is never stored — only its class and a hash."
            )
    return None
