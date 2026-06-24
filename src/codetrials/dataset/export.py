"""Export a suite as a portable benchmark dataset.

Hidden tests are never written in the clear — only a hashed manifest — so a
published dataset cannot leak the checks it grades against.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import yaml

from codetrials import __version__
from codetrials.runtime import normalize_command
from codetrials.schemas.suite import SuiteConfig, TaskConfig, VerificationConfig

DATASET_MANIFEST = "codetrials.dataset.yaml"


@dataclass(frozen=True, slots=True)
class DatasetExport:
    directory: str
    name: str
    task_count: int


def export_dataset(suite: SuiteConfig, out_dir: Path) -> DatasetExport:
    """Write the suite to ``out_dir`` in the CodeTrials dataset layout."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks_dir = out_dir / "tasks"
    tasks_dir.mkdir(exist_ok=True)
    task_ids: list[str] = []
    for task in suite.tasks:
        _export_task(task, tasks_dir / task.id)
        task_ids.append(task.id)

    manifest = {
        "name": suite.name,
        "version": "1.0",
        "codetrials_version": __version__,
        "task_count": len(task_ids),
        "tasks": task_ids,
    }
    (out_dir / DATASET_MANIFEST).write_text(
        yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8"
    )
    return DatasetExport(directory=str(out_dir), name=suite.name, task_count=len(task_ids))


def _export_task(task: TaskConfig, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "prompt.md").write_text(task.prompt, encoding="utf-8")

    public = [check for check in task.verify if check.visibility == "public"]
    hidden = [check for check in task.verify if check.visibility == "hidden"]

    task_doc: dict[str, object] = {
        "id": task.id,
        "title": task.title,
        "base_ref": task.base_ref,
        "reference_ref": task.reference_ref,
        "tags": list(task.tags),
        "allowed_globs": list(task.allowed_globs),
        "forbidden_globs": list(task.forbidden_globs),
        "public_tests": [_public_check(check) for check in public],
    }
    (directory / "task.yaml").write_text(
        yaml.safe_dump(task_doc, sort_keys=False), encoding="utf-8"
    )

    (directory / "hidden_tests_manifest.json").write_text(
        json.dumps(
            {
                "count": len(hidden),
                "checks": [_hidden_manifest(check) for check in hidden],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    (directory / "metadata.json").write_text(
        json.dumps(
            {
                "id": task.id,
                "title": task.title,
                "tags": list(task.tags),
                "base_ref": task.base_ref,
                "reference_ref": task.reference_ref,
                "public_check_count": len(public),
                "hidden_check_count": len(hidden),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def _public_check(check: VerificationConfig) -> dict[str, object]:
    return {
        "name": check.name,
        "command": list(normalize_command(check.command)),
        "required": check.required,
        "expected": check.expected,
    }


def _hidden_manifest(check: VerificationConfig) -> dict[str, object]:
    command = " ".join(normalize_command(check.command))
    digest = hashlib.sha256(command.encode("utf-8")).hexdigest()
    return {"name": check.name, "command_sha256": digest, "expected": check.expected}
