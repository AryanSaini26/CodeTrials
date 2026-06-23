"""Risk findings and secret-safe content handling."""

from codetrials.risk.engine import evaluate_findings, risk_penalty
from codetrials.risk.secrets import SanitizedText, SecretMatch, scan_and_redact
from codetrials.risk.security import (
    detect_dangerous_commands,
    detect_security_findings,
)

__all__ = [
    "SanitizedText",
    "SecretMatch",
    "detect_dangerous_commands",
    "detect_security_findings",
    "evaluate_findings",
    "risk_penalty",
    "scan_and_redact",
]
