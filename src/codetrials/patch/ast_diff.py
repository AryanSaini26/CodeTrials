"""Lightweight textual similarity between two patches.

This is a text/path heuristic that needs no parser. A tree-sitter-based AST
similarity could be layered on later behind the same interface.
"""

from __future__ import annotations

import difflib


def text_similarity(a: str, b: str) -> float:
    """Return a 0..1 similarity ratio between two patch texts."""
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()
