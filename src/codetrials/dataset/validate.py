"""Validate the structure and leak-safety of an exported dataset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import yaml

from codetrials.dataset.export import DATASET_MANIFEST


def validate_dataset(directory: Path) -> tuple[str, ...]:
    """Return a list of problems; empty means the dataset is well-formed."""
    problems: list[str] = []
    manifest_path = directory / DATASET_MANIFEST
    if not manifest_path.is_file():
        return (f"missing {DATASET_MANIFEST}",)
    try:
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        return (f"invalid manifest: {error}",)
    if not isinstance(manifest, dict):
        return ("manifest is not a mapping",)

    task_ids = cast("dict[str, object]", manifest).get("tasks", [])
    if not isinstance(task_ids, list):
        return ("manifest 'tasks' is not a list",)

    for raw_id in cast("list[object]", task_ids):
        task_id = str(raw_id)
        task_dir = directory / "tasks" / task_id
        if not task_dir.is_dir():
            problems.append(f"{task_id}: missing task directory")
            continue
        for required in ("task.yaml", "prompt.md", "metadata.json", "hidden_tests_manifest.json"):
            if not (task_dir / required).is_file():
                problems.append(f"{task_id}: missing {required}")
        problems.extend(_check_hidden_safety(task_id, task_dir))
    return tuple(problems)


def _check_hidden_safety(task_id: str, task_dir: Path) -> list[str]:
    manifest_path = task_dir / "hidden_tests_manifest.json"
    if not manifest_path.is_file():
        return []
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return [f"{task_id}: invalid hidden manifest: {error}"]
    if not isinstance(payload, dict):
        return [f"{task_id}: hidden manifest is not an object"]
    checks = cast("dict[str, object]", payload).get("checks", [])
    if not isinstance(checks, list):
        return [f"{task_id}: hidden manifest 'checks' is not a list"]
    problems: list[str] = []
    for entry in cast("list[object]", checks):
        if not isinstance(entry, dict):
            continue
        check = cast("dict[str, object]", entry)
        # Hidden checks must be hashed, never include a raw command.
        if "command" in check or "command_sha256" not in check:
            problems.append(f"{task_id}: hidden check exposes a raw command (leak)")
    return problems
