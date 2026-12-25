"""Choose the original benchmark jobs without running models for unrelated changes."""

import json
import os
import subprocess
from pathlib import Path, PurePosixPath


def matches(path: str, pattern: str) -> bool:
    if pattern == "**":
        return True
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-2])
    return path.count("/") == pattern.count("/") and PurePosixPath(path).match(pattern)


def select(event: str, paths: list[str], choice: str = "") -> list[str]:
    rules: dict[str, dict[str, list[str]]] = json.loads(
        Path(__file__).with_name("replay_paths.json").read_text()
    )
    if event == "workflow_dispatch":
        if choice not in rules:
            raise ValueError("Select a listed experiment")
        return [choice]
    return [
        key
        for key, events in rules.items()
        if any(matches(path, pattern) for pattern in events.get(event, []) for path in paths)
    ]


def main() -> None:
    event = os.environ["GITHUB_EVENT_NAME"]
    paths: list[str] = []
    if event != "workflow_dispatch":
        before, after = os.environ["BEFORE"], os.environ["AFTER"]
        if event == "push":
            event = os.environ["GITHUB_REF_NAME"]
            if not before.strip("0"):
                before = subprocess.check_output(
                    ["git", "hash-object", "-t", "tree", "/dev/null"], text=True
                ).strip()
            revision = [before, after]
        else:
            revision = [f"{before}...{after}"]
        files = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", "-z", *revision, "--"]
        )
        paths = [os.fsdecode(p) for p in files.split(b"\0") if p]
    print("jobs=" + json.dumps(select(event, paths, os.getenv("EXPERIMENT", ""))))


if __name__ == "__main__":
    main()
