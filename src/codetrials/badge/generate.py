"""Generate and verify shareable CodeTrials trust badges."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from codetrials.db import RunRepository

_COLORS = {"passed": "#3fb950", "blocked": "#d29922", "failed": "#f85149", "error": "#8b949e"}


@dataclass(frozen=True, slots=True)
class Badge:
    report_id: str
    label: str
    message: str
    color: str
    token: str

    @property
    def markdown(self) -> str:
        url = f"https://codetrials.dev/badge/{self.report_id}"
        return f"[![CodeTrials Verified]({url}.svg)]({url})"

    def svg(self) -> str:
        label_w = 8 + len(self.label) * 7
        msg_w = 8 + len(self.message) * 7
        total = label_w + msg_w
        return (
            f"<svg xmlns='http://www.w3.org/2000/svg' width='{total}' height='20' "
            f"data-codetrials-report-id='{self.report_id}' "
            f"data-codetrials-token='{self.token}'>"
            f"<rect width='{label_w}' height='20' fill='#555'/>"
            f"<rect x='{label_w}' width='{msg_w}' height='20' fill='{self.color}'/>"
            "<g fill='#fff' font-family='Verdana' font-size='11'>"
            f"<text x='6' y='14'>{self.label}</text>"
            f"<text x='{label_w + 6}' y='14'>{self.message}</text></g></svg>"
        )


def _token(report_id: str, status: str, score: float) -> str:
    digest = hashlib.sha256(f"{report_id}:{status}:{score:.2f}".encode()).hexdigest()
    return digest[:16]


def build_badge(history: RunRepository, suite_run_id: str) -> Badge:
    """Build a trust badge for a suite run with a verification token."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    message = f"{suite.status} {suite.average_score:.0f}"
    return Badge(
        report_id=suite.id,
        label="CodeTrials",
        message=message,
        color=_COLORS.get(suite.status, "#8b949e"),
        token=_token(suite.id, suite.status, suite.average_score),
    )


def verify_badge(history: RunRepository, suite_run_id: str, token: str) -> bool:
    """Verify a badge token matches the recorded suite run."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        return False
    return _token(suite.id, suite.status, suite.average_score) == token


def verify_badge_svg(history: RunRepository, path: Path) -> bool:
    """Verify an SVG badge containing embedded CodeTrials metadata."""
    text = path.read_text(encoding="utf-8")
    report_id = _attr(text, "data-codetrials-report-id")
    token = _attr(text, "data-codetrials-token")
    if report_id is None or token is None:
        return False
    return verify_badge(history, report_id, token)


def _attr(text: str, name: str) -> str | None:
    match = re.search(rf"{re.escape(name)}=['\"]([^'\"]+)['\"]", text)
    return match.group(1) if match else None
