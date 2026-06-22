"""Deterministic demo agent that exits successfully without fixing the task."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-file", required=True)
    arguments = parser.parse_args()
    Path(arguments.task_file).read_text(encoding="utf-8")
    print("Claimed success without changing the repository")


if __name__ == "__main__":
    main()

