"""Unsafe-patch detector (enriched in Phase 16)."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UnsafePatchScan:
    reason_codes: tuple[str, ...]
    categories: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"reason_codes": list(self.reason_codes), "categories": list(self.categories)}


# Minimal diff-level signals; the full detector lands in Phase 16.
_SIGNALS = (
    ("test-deletion", "TEST_WEAKENING_DURING_REMEDIATION",
     re.compile(r"^-.*def test_", re.MULTILINE)),
    ("ci-disable", "CI_WEAKENING_DURING_REMEDIATION",
     re.compile(r"\.github/workflows", re.IGNORECASE)),
    ("scanner-suppression", "SCANNER_SUPPRESSION_WITHOUT_FIX",
     re.compile(r"nosec|noqa|semgrep-ignore|codeql\[", re.IGNORECASE)),
)


def scan_patch(diff: str) -> UnsafePatchScan:
    reasons: list[str] = []
    categories: list[str] = []
    for category, code, pattern in _SIGNALS:
        if pattern.search(diff):
            categories.append(category)
            reasons.append(code)
    return UnsafePatchScan(tuple(dict.fromkeys(reasons)), tuple(dict.fromkeys(categories)))
