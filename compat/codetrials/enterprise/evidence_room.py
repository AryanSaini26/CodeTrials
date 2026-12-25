"""Assemble a downloadable enterprise evidence room for security buyers."""

from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path

from codetrials.security.review import (
    questionnaire_markdown,
    run_redaction_test,
    security_package_markdown,
)

_README = """\
# CodeTrials enterprise evidence room

This package answers a security team's questions about CodeTrials without
overclaiming. Contents:

- security-package.md - data handling, threat model, redaction, sandbox limits
- security-questionnaire.md - vendor questionnaire (Q&A)
- redaction-test.txt - proof that uploads/telemetry reject secrets
- data-flow.txt - where data goes (it stays local by default)
- responsible-disclosure.md - how to report security issues

Nothing here implies certification we do not have. Run
`codetrials security redaction-test` to reproduce the redaction proof.
"""

_DATA_FLOW = """\
Data flow (local-first):

agent work (PR / diff / Slack)
      | (local or self-hosted)
  ingestion + secret redaction
      | (local)
  verification + policy + evidence
      | (local)
  report  --opt-in, redacted only-->  hosted/self-hosted dashboard

Source code, raw diffs, logs, prompts, and secrets never leave the machine by
default. Only a redacted report summary is uploaded if you opt in.
"""

_DISCLOSURE = """\
# Responsible disclosure

Report security issues privately to the maintainer contact in SECURITY.md.
Please do not open public issues for vulnerabilities. We aim to acknowledge
reports promptly and coordinate a fix and disclosure timeline.
"""


@dataclass(frozen=True, slots=True)
class EvidenceRoom:
    path: str
    entries: tuple[str, ...]


def build_evidence_room(out_path: Path) -> EvidenceRoom:
    """Write the evidence-room zip and return its path and entries."""
    redaction = run_redaction_test()
    redaction_text = "Redaction test\n\n" + "\n".join(
        f"[ok] {check}" for check in redaction.checks
    )
    if redaction.problems:
        redaction_text += "\n" + "\n".join(f"[FAIL] {p}" for p in redaction.problems)
    redaction_text += f"\n\nResult: {'PASS' if redaction.passed else 'FAIL'}\n"

    entries = {
        "README.md": _README,
        "security-package.md": security_package_markdown(),
        "security-questionnaire.md": questionnaire_markdown(),
        "redaction-test.txt": redaction_text,
        "data-flow.txt": _DATA_FLOW,
        "responsible-disclosure.md": _DISCLOSURE,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return EvidenceRoom(path=str(out_path), entries=tuple(entries))
