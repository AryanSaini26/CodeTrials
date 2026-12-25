"""CWE repair-pattern library.

Structured security repair patterns guide remediation instead of vague prompts. Each pattern
declares the CWE/category it addresses, applicable languages, required verification checks,
forbidden changes, and safe guidance. Patterns feed the remediation planner and the patch
verifier.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from codetrials.remediation.model import Finding


@dataclass(frozen=True, slots=True)
class RepairPattern:
    id: str
    cwe: str | None
    category: str
    title: str
    applicable_languages: tuple[str, ...]
    required_checks: tuple[str, ...]
    forbidden_changes: tuple[str, ...]
    guidance: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        for key in ("applicable_languages", "required_checks", "forbidden_changes", "guidance"):
            data[key] = list(getattr(self, key))
        return data


_FORBIDDEN = ("test_weakening", "ci_weakening", "scanner_suppression")


REPAIR_PATTERNS: tuple[RepairPattern, ...] = (
    RepairPattern(
        "cwe-89-parameterized-query", "CWE-89", "sqli",
        "Replace string-concatenated SQL with a parameterized query",
        ("python", "javascript", "typescript", "java"),
        ("regression_test", "existing_tests"), _FORBIDDEN,
        ("use parameterized query APIs", "preserve existing behavior",
         "do not add broad allowlists"),
    ),
    RepairPattern(
        "cwe-79-output-encoding", "CWE-79", "xss",
        "Encode/escape user input on output",
        ("javascript", "typescript", "python"),
        ("regression_test", "existing_tests"), _FORBIDDEN,
        ("escape output by context", "prefer framework auto-escaping",
         "do not disable templating safety"),
    ),
    RepairPattern(
        "cwe-22-path-canonicalization", "CWE-22", "path_traversal",
        "Canonicalize and confine file paths to an allowed root",
        ("python", "javascript", "typescript", "go"),
        ("regression_test", "existing_tests"), _FORBIDDEN,
        ("resolve to an absolute path and verify it is within the allowed root",
         "reject traversal sequences", "do not trust user-supplied paths"),
    ),
    RepairPattern(
        "cwe-78-safe-subprocess", "CWE-78", "command_injection",
        "Use argument lists instead of a shell string",
        ("python", "javascript", "typescript"),
        ("regression_test", "existing_tests"), _FORBIDDEN,
        ("pass arguments as a list", "avoid shell=True / string interpolation",
         "validate or allowlist commands"),
    ),
    RepairPattern(
        "cwe-918-ssrf-allowlist", "CWE-918", "ssrf",
        "Restrict outbound requests to an allowlist and block internal ranges",
        ("python", "javascript", "typescript"),
        ("mocked_network", "existing_tests"), _FORBIDDEN,
        ("deny internal/metadata ranges", "resolve and validate the target host",
         "use a network broker where available"),
    ),
    RepairPattern(
        "cwe-798-remove-hardcoded-credential", "CWE-798", "secret",
        "Remove the hardcoded credential and load it from a secret store",
        ("python", "javascript", "typescript", "java", "go"),
        ("no_secret_leak", "existing_tests"), _FORBIDDEN,
        ("remove the secret from source", "load from environment/secret manager",
         "add ignore + scanner guard", "recommend rotation (do not claim it occurred)"),
    ),
    RepairPattern(
        "dependency-cve-upgrade", None, "dependency",
        "Upgrade the vulnerable dependency to a fixed version",
        ("javascript", "typescript", "python"),
        ("dependency_compatibility", "existing_tests"), _FORBIDDEN,
        ("bump to the minimal fixed version", "update the lockfile",
         "avoid unrelated dependency churn"),
    ),
    RepairPattern(
        "secret-removal", None, "secret",
        "Remove a leaked secret and add prevention controls",
        ("python", "javascript", "typescript"),
        ("no_secret_leak", "existing_tests"), _FORBIDDEN,
        ("remove the secret", "update .gitignore", "add a secret-scanning guard"),
    ),
    RepairPattern(
        "cwe-502-safe-deserialization", "CWE-502", "deserialization",
        "Replace unsafe deserialization with a safe loader/allowlist",
        ("python", "javascript", "typescript", "java"),
        ("regression_test", "existing_tests"), _FORBIDDEN,
        ("use safe loaders (e.g. yaml.safe_load)", "allowlist permitted types",
         "never deserialize untrusted input into arbitrary objects"),
    ),
    RepairPattern(
        "cwe-862-authorization-check", "CWE-862", "auth",
        "Add the missing authorization check",
        ("python", "javascript", "typescript"),
        ("regression_test", "existing_tests"), _FORBIDDEN,
        ("enforce authorization on the protected route", "deny by default",
         "do not broaden existing access"),
    ),
)

_BY_ID = {p.id: p for p in REPAIR_PATTERNS}


def list_patterns() -> list[RepairPattern]:
    return list(REPAIR_PATTERNS)


def get_pattern(pattern_id: str) -> RepairPattern | None:
    return _BY_ID.get(pattern_id)


def match_pattern(finding: Finding) -> RepairPattern | None:
    """Map a finding to a repair pattern by CWE first, then category."""
    if finding.cwe:
        for pattern in REPAIR_PATTERNS:
            if pattern.cwe and pattern.cwe.upper() == finding.cwe.upper():
                return pattern
    for pattern in REPAIR_PATTERNS:
        if pattern.category == finding.category:
            return pattern
    return None


def validate_patterns() -> list[str]:
    problems: list[str] = []
    seen: set[str] = set()
    for pattern in REPAIR_PATTERNS:
        if pattern.id in seen:
            problems.append(f"duplicate pattern id: {pattern.id}")
        seen.add(pattern.id)
        if not pattern.required_checks:
            problems.append(f"{pattern.id}: no required checks")
        if set(_FORBIDDEN) - set(pattern.forbidden_changes):
            problems.append(f"{pattern.id}: missing baseline forbidden changes")
        if not pattern.guidance:
            problems.append(f"{pattern.id}: no guidance")
    return problems


def explain_pattern(pattern: RepairPattern) -> str:
    lines = [
        f"# {pattern.title} ({pattern.id})",
        "",
        f"CWE: {pattern.cwe or 'n/a'} · category: {pattern.category}",
        f"Languages: {', '.join(pattern.applicable_languages)}",
        f"Required checks: {', '.join(pattern.required_checks)}",
        f"Forbidden changes: {', '.join(pattern.forbidden_changes)}",
        "",
        "## Guidance",
    ]
    lines += [f"- {g}" for g in pattern.guidance]
    lines.append("")
    return "\n".join(lines)
