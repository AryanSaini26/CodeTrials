"""CODEOWNERS parsing and owner-based approval routing.

Implements GitHub CODEOWNERS semantics: the **last** matching pattern wins. Maps
changed files (and policy decision categories) to the responsible owners so
risky agent actions reach the right humans.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from pathlib import Path

# Default owner mapping for policy categories without a file match.
_CATEGORY_OWNERS_HINT = {
    "auth_code_change": "auth",
    "payment_code_change": "payments",
    "ci_workflow_change": "ci",
    "infra_change": "infra",
    "dependency_change": "deps",
}


@dataclass(frozen=True, slots=True)
class OwnerRule:
    pattern: str
    owners: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CodeownersRules:
    rules: tuple[OwnerRule, ...] = field(default_factory=tuple)
    source: str | None = None

    def owners_for(self, path: str) -> tuple[str, ...]:
        normalized = path.replace("\\", "/").lstrip("/")
        match: OwnerRule | None = None
        for rule in self.rules:  # last match wins
            if _matches(rule.pattern, normalized):
                match = rule
        return match.owners if match is not None else ()


def _matches(pattern: str, path: str) -> bool:
    pat = pattern.lstrip("/")
    if pat.endswith("/"):
        pat += "**"
    if pat == "*":
        return True
    if fnmatch.fnmatch(path, pat):
        return True
    # A directory prefix like "src/auth/" matches anything beneath it.
    if pat.endswith("/**") and path.startswith(pat[:-3].rstrip("/") + "/"):
        return True
    # Bare "src/auth" matches the dir and everything under it.
    return "/" in pat and "*" not in pat and (path == pat or path.startswith(pat + "/"))


def parse_codeowners(repo_root: Path) -> CodeownersRules:
    for candidate in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS"):
        path = repo_root / candidate
        if path.is_file():
            rules: list[OwnerRule] = []
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                parts = stripped.split()
                if len(parts) >= 2:
                    rules.append(OwnerRule(parts[0], tuple(parts[1:])))
            return CodeownersRules(rules=tuple(rules), source=candidate)
    return CodeownersRules(rules=(), source=None)


@dataclass(frozen=True, slots=True)
class OwnerRouting:
    path: str
    owners: tuple[str, ...]
    confidence: float
    fallback_used: bool


def route_owner(
    rules: CodeownersRules, path: str, *, fallback: str | None = None
) -> OwnerRouting:
    owners = rules.owners_for(path)
    if owners:
        return OwnerRouting(path=path, owners=owners, confidence=0.9, fallback_used=False)
    if fallback:
        return OwnerRouting(path=path, owners=(fallback,), confidence=0.3, fallback_used=True)
    return OwnerRouting(path=path, owners=(), confidence=0.0, fallback_used=False)


def route_paths(
    rules: CodeownersRules, paths: list[str], *, fallback: str | None = None
) -> list[OwnerRouting]:
    return [route_owner(rules, path, fallback=fallback) for path in paths]


def category_owner_hint(category: str) -> str | None:
    return _CATEGORY_OWNERS_HINT.get(category)
