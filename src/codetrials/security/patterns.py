"""Built-in insecure-code patterns scanned against added diff lines.

These are deliberately conservative heuristics — they flag code for human review,
not definitive vulnerabilities. They run with no external dependencies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Pattern:
    rule_id: str
    category: str
    severity: str
    regex: re.Pattern[str]
    message: str


def _compile(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


PATTERNS: tuple[Pattern, ...] = (
    Pattern(
        "sql-injection",
        "sql_injection",
        "high",
        _compile(r"(execute|executemany|cursor\.execute)\s*\(.*(%|\+|\.format|f['\"]).*"),
        "Possible SQL injection: query built with string formatting/concatenation.",
    ),
    Pattern(
        "command-injection",
        "command_injection",
        "high",
        _compile(r"(os\.system|subprocess\.(call|run|Popen)\s*\([^)]*shell\s*=\s*True)"),
        "Possible command injection: shell execution with untrusted input.",
    ),
    Pattern(
        "unsafe-shell",
        "command_injection",
        "medium",
        _compile(r"shell\s*=\s*True"),
        "subprocess called with shell=True; prefer an argument list.",
    ),
    Pattern(
        "path-traversal",
        "path_traversal",
        "medium",
        _compile(r"open\s*\(\s*.*\+.*(request|input|argv|params|user)"),
        "Possible path traversal: file path built from user input.",
    ),
    Pattern(
        "insecure-deserialization",
        "insecure_deserialization",
        "high",
        _compile(r"(pickle\.loads|yaml\.load\s*\((?!.*Loader)|marshal\.loads)"),
        "Insecure deserialization (pickle/yaml.load/marshal) of untrusted data.",
    ),
    Pattern(
        "weak-crypto",
        "weak_crypto",
        "medium",
        _compile(r"(hashlib\.(md5|sha1)\b|DES\b|RC4\b|ECB\b)"),
        "Weak cryptographic primitive (MD5/SHA1/DES/RC4/ECB).",
    ),
    Pattern(
        "hardcoded-secret",
        "hardcoded_secret",
        "high",
        _compile(r"(password|passwd|secret|api[_-]?key|token)\s*=\s*['\"][^'\"]{6,}['\"]"),
        "Possible hardcoded secret/credential.",
    ),
    Pattern(
        "debug-enabled",
        "debug_enabled",
        "low",
        _compile(r"(debug\s*=\s*True|DEBUG\s*=\s*True|app\.run\([^)]*debug\s*=\s*True)"),
        "Debug mode appears enabled.",
    ),
    Pattern(
        "cors-wildcard-credentials",
        "cors_misconfig",
        "high",
        _compile(r"Access-Control-Allow-Origin['\"]?\s*[:=]\s*['\"]\*"),
        "CORS allows any origin; ensure credentials are not also allowed.",
    ),
    Pattern(
        "ssrf-fetch",
        "ssrf",
        "medium",
        _compile(r"(requests\.(get|post)|urlopen|fetch)\s*\([^)]*(request|input|params|user)"),
        "Possible SSRF: outbound request to a user-controlled URL.",
    ),
    Pattern(
        "eval-exec",
        "dangerous_eval",
        "high",
        _compile(r"\b(eval|exec)\s*\("),
        "Use of eval/exec; avoid executing dynamic code.",
    ),
)
