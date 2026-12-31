"""Downstream retained-output checks. These are not tests from the Black repository."""

import black
import pytest


@pytest.mark.parametrize("tail", [58, 59, 60])
@pytest.mark.parametrize("text", ["CA", "\U0001f1e8\U0001f1e6"], ids=["ascii", "canada"])
def test_keep_one_line(text: str, tail: int) -> None:
    # Six inputs that fit under Black's original 88-column limit.
    source = f'result = transform("{text}", "{"x" * tail}")\n'
    assert black.format_str(source, mode=black.Mode(line_length=88)) == source
