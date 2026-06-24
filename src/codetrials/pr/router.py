"""Route changed files to the security packs and checks worth running.

The router is a heuristic triage step: it looks at *which* files a PR touches and
recommends the packs and focus areas most relevant to that change, so a gate can
run the right checks instead of everything.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Each rule: a compiled path pattern, the focus area, and packs to recommend.
_RULES: tuple[tuple[re.Pattern[str], str, tuple[str, ...]], ...] = (
    (re.compile(r"(^|/)(auth|login|session|oauth|jwt|password|crypto)"), "authentication",
     ("python-web", "node-api")),
    (re.compile(r"(^|/)(sql|query|queries|db|database|models?)\b|\.sql$"), "data-access",
     ("python-web",)),
    (re.compile(r"\.github/workflows/|(^|/)(ci|cd|pipeline)\b|Dockerfile|docker-compose"),
     "ci-cd", ("ci-safety",)),
    (re.compile(
        r"(^|/)(package\.json|package-lock\.json|pnpm-lock\.yaml|yarn\.lock|"
        r"requirements\.txt|pyproject\.toml|poetry\.lock|uv\.lock|go\.mod|Cargo\.toml)$"
    ), "dependencies", ("ci-safety",)),
    (re.compile(r"(^|/)(config|settings|env|secrets?)\b|\.env"), "configuration",
     ("secrets",)),
    (re.compile(r"(^|/)(api|routes?|handlers?|controllers?|endpoints?)\b"), "api-surface",
     ("node-api", "python-web")),
)

_TEST_PATTERN = re.compile(r"(^|/)tests?/|(^|/)test_|_test\.|\.spec\.|\.test\.")


@dataclass(frozen=True, slots=True)
class FileRoute:
    path: str
    areas: tuple[str, ...]
    is_test: bool


@dataclass(frozen=True, slots=True)
class RouteResult:
    files: tuple[FileRoute, ...]
    areas: tuple[str, ...]
    recommended_packs: tuple[str, ...]
    test_files: int

    @property
    def touches_tests(self) -> bool:
        return self.test_files > 0


def route_changes(changed_files: tuple[str, ...]) -> RouteResult:
    """Map changed files to focus areas and recommended packs."""
    routes: list[FileRoute] = []
    areas: list[str] = []
    packs: list[str] = []
    test_count = 0
    for path in changed_files:
        lowered = path.lower()
        file_areas: list[str] = []
        for pattern, area, rule_packs in _RULES:
            if pattern.search(lowered):
                if area not in file_areas:
                    file_areas.append(area)
                if area not in areas:
                    areas.append(area)
                for pack in rule_packs:
                    if pack not in packs:
                        packs.append(pack)
        is_test = bool(_TEST_PATTERN.search(lowered))
        if is_test:
            test_count += 1
        routes.append(FileRoute(path=path, areas=tuple(file_areas), is_test=is_test))
    # "secrets" is always worth a pass on any code change.
    if changed_files and "secrets" not in packs:
        packs.append("secrets")
    return RouteResult(
        files=tuple(routes),
        areas=tuple(areas),
        recommended_packs=tuple(packs),
        test_files=test_count,
    )
