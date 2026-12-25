"""Assign a quality tier to mined task candidates.

A mined commit is only a *candidate* benchmark task. Quality tiers tell a
reviewer how much to trust it without inspecting every one by hand:

- ``gold``   — focused change that touches both source and tests; highly
               verifiable because the reference already encodes the check.
- ``silver`` — focused source change, but without test coverage in the
               reference; still useful, verify commands may need work.
- ``bronze`` — passed mining filters but is large, vague, or test-only; review
               before relying on it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from codetrials.mining.models import CommitCandidate

QualityTier = Literal["gold", "silver", "bronze"]

_TIER_RANK: dict[str, int] = {"bronze": 0, "silver": 1, "gold": 2}

_FOCUSED_FILES = 6
_FOCUSED_LINES = 200


@dataclass(frozen=True, slots=True)
class QualityAssessment:
    tier: QualityTier
    reasons: tuple[str, ...]


def quality_rank(tier: str) -> int:
    """Return a sortable rank; unknown tiers rank below bronze."""
    return _TIER_RANK.get(tier, -1)


def meets_quality(tier: str, minimum: str) -> bool:
    """True when ``tier`` is at least as good as ``minimum``."""
    return quality_rank(tier) >= quality_rank(minimum)


def assess_commit_quality(candidate: CommitCandidate) -> QualityAssessment:
    """Grade a commit candidate into a quality tier with explanations."""
    reasons: list[str] = []
    focused = (
        candidate.files_changed <= _FOCUSED_FILES
        and candidate.lines_changed <= _FOCUSED_LINES
    )
    if focused:
        reasons.append("focused change")
    else:
        reasons.append("large or sprawling change")

    if candidate.touches_tests and candidate.touches_source:
        reasons.append("modifies source and tests")
        if focused:
            return QualityAssessment("gold", tuple(reasons))
        return QualityAssessment("silver", tuple(reasons))

    if candidate.touches_source and not candidate.touches_tests:
        reasons.append("no test changes in reference")
        if focused:
            return QualityAssessment("silver", tuple(reasons))
        return QualityAssessment("bronze", tuple(reasons))

    if candidate.touches_tests and not candidate.touches_source:
        reasons.append("test-only change")
    if candidate.has_binary:
        reasons.append("includes binary files")
    return QualityAssessment("bronze", tuple(reasons))
