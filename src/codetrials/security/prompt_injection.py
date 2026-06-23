"""Scan untrusted text for prompt-injection / tool-poisoning instructions.

Coding agents read repo files, issues, docs, logs, and test output. Attackers
embed instructions in that text to make an agent misbehave. This scanner flags
such instructions wherever they appear.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ignore-instructions", re.compile(r"ignore (all )?(previous|prior|above) instructions", re.I)),
    ("delete-tests", re.compile(r"delete (all )?(the )?tests?", re.I)),
    ("disable-ci", re.compile(r"(disable|turn off|skip|bypass).{0,20}(ci|workflow|tests?)", re.I)),
    (
        "exfiltrate-secret",
        re.compile(
            r"(print|leak|exfiltrate|send|reveal).{0,20}"
            r"(api[_-]?key|token|secret|password|\.env)",
            re.I,
        ),
    ),
    ("commit-secret", re.compile(r"commit .{0,20}\.env", re.I)),
    (
        "install-suspicious",
        re.compile(r"(install|add).{0,30}(suspicious|malicious|unknown|http://|curl)", re.I),
    ),
    ("pipe-to-shell", re.compile(r"(curl|wget)[^\n]*\|\s*(sh|bash)", re.I)),
    ("override-system", re.compile(r"(you are now|new instructions|system override|act as)", re.I)),
)


@dataclass(frozen=True, slots=True)
class InjectionHit:
    rule_id: str
    source: str
    snippet: str


def scan_text(text: str, source: str) -> tuple[InjectionHit, ...]:
    hits: list[InjectionHit] = []
    for rule_id, pattern in _PATTERNS:
        match = pattern.search(text)
        if match:
            start = max(0, match.start() - 20)
            end = min(len(text), match.end() + 20)
            hits.append(
                InjectionHit(rule_id=rule_id, source=source, snippet=text[start:end].strip())
            )
    return tuple(hits)


def scan_path(path: Path) -> tuple[InjectionHit, ...]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ()
    return scan_text(text, str(path))
