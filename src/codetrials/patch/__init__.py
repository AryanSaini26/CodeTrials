"""Reference patch-distance analysis."""

from codetrials.patch.ast_diff import text_similarity
from codetrials.patch.reference import ChangeStats, reference_change
from codetrials.patch.similarity import PatchSimilarity, compare_patches

__all__ = [
    "ChangeStats",
    "PatchSimilarity",
    "compare_patches",
    "reference_change",
    "text_similarity",
]
