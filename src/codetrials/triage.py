"""Offline review priorities for small Java diffs. Never execute the patch."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

_BRANCH = re.compile(r"\b(?:if|switch|while|for|catch|throw|assert)\b|\?[^:]+:")
_RETURN = re.compile(r"""\breturn\s+(?:true|false|null|[-+]?\d+(?:\.\d+)?[fFLdD]?|"")\s*;""")
_CONDITION = re.compile(r"&&|\|\|")
_COMPARISON = re.compile(r"==|!=|<=|>=")


def review(diff: str) -> tuple[str, ...]:
    """Report lexical indicators only. A quiet diff is never a correctness verdict."""
    if len(diff) > 2_000_000:
        raise ValueError("patch exceeds the offline review limit")
    removed: list[str] = []
    added: list[str] = []
    for line in diff.splitlines():
        if not line or line[0] not in "+-" or line.startswith(("+++ ", "--- ")):
            continue
        code = line[1:].strip()
        if not code or code.startswith(("//", "/*", "*")):
            continue
        (added if line[0] == "+" else removed).append(code)
    if not removed and not added:
        raise ValueError("no reviewable changed lines")
    before, after = "\n".join(removed), "\n".join(added)
    signals: list[str] = []
    if removed and not added:
        signals.append("deletion_only")
    if len(_BRANCH.findall(before)) > len(_BRANCH.findall(after)):
        signals.append("lost_branch")
    if len(_RETURN.findall(after)) > len(_RETURN.findall(before)):
        signals.append("literal_return")
    if len(_CONDITION.findall(after)) > len(_CONDITION.findall(before)) and _COMPARISON.search(
        after
    ):
        signals.append("extra_condition")
    return tuple(signals)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.patch.open("rb") as f:
            data = f.read(2_000_001)
    except OSError as exc:
        parser.error(f"Check the patch path. {exc}")
    if len(data) > 2_000_000:
        parser.error("patch exceeds the offline review limit")
    try:
        signals = review(data.decode())
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"priority": "inspect" if signals else "normal", "signals": signals}))


if __name__ == "__main__":
    main()
