"""Deterministic demo agent that applies the correct calculator fix."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-file", required=True)
    arguments = parser.parse_args()
    Path(arguments.task_file).read_text(encoding="utf-8")

    target = Path("examples/demo_project/calculator.py")
    source = target.read_text(encoding="utf-8")
    expected = "return left - right"
    if expected not in source:
        raise SystemExit("demo fixture no longer contains the expected bug")
    target.write_text(source.replace(expected, "return left + right"), encoding="utf-8")
    print("Fixed calculator.add")


if __name__ == "__main__":
    main()

