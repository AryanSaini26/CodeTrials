from __future__ import annotations

import json
from pathlib import Path

from codetrials.config import load_suite
from codetrials.dataset import export_dataset, validate_dataset

_SUITE = """version: "0.1"
name: dataset-suite
repo:
  path: .
  default_base_ref: HEAD
agents:
  - name: generic
    adapter: shell
    command_template: [agent, --task-file, "{task_file}"]
tasks:
  - id: task-one
    title: Fix the bug
    prompt: |
      Make the failing test pass without weakening it.
    base_ref: HEAD
    reference_ref: HEAD
    tags: [bugfix]
    allowed_globs: [src/**]
    verify:
      - name: public-tests
        command: [pytest, tests/public]
        required: true
      - name: hidden-tests
        command: [pytest, tests/hidden]
        required: true
        visibility: hidden
"""


def _suite(tmp_path: Path) -> Path:
    path = tmp_path / "suite.yaml"
    path.write_text(_SUITE, encoding="utf-8")
    return path


def test_export_dataset_layout(tmp_path: Path) -> None:
    suite = load_suite(_suite(tmp_path))
    out = tmp_path / "dataset"
    result = export_dataset(suite, out)
    assert result.task_count == 1
    assert (out / "codetrials.dataset.yaml").is_file()
    task_dir = out / "tasks" / "task-one"
    assert (task_dir / "task.yaml").is_file()
    assert (task_dir / "prompt.md").is_file()
    assert (task_dir / "metadata.json").is_file()
    assert (task_dir / "hidden_tests_manifest.json").is_file()


def test_hidden_tests_are_hashed_not_exposed(tmp_path: Path) -> None:
    suite = load_suite(_suite(tmp_path))
    out = tmp_path / "dataset"
    export_dataset(suite, out)
    manifest = json.loads(
        (out / "tasks" / "task-one" / "hidden_tests_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["count"] == 1
    check = manifest["checks"][0]
    assert "command_sha256" in check
    assert "command" not in check
    # The raw hidden command must not appear anywhere in the task export.
    task_yaml = (out / "tasks" / "task-one" / "task.yaml").read_text(encoding="utf-8")
    assert "tests/hidden" not in task_yaml


def test_validate_clean_dataset(tmp_path: Path) -> None:
    suite = load_suite(_suite(tmp_path))
    out = tmp_path / "dataset"
    export_dataset(suite, out)
    assert validate_dataset(out) == ()


def test_validate_detects_leaked_hidden_command(tmp_path: Path) -> None:
    suite = load_suite(_suite(tmp_path))
    out = tmp_path / "dataset"
    export_dataset(suite, out)
    manifest_path = out / "tasks" / "task-one" / "hidden_tests_manifest.json"
    manifest_path.write_text(
        json.dumps({"count": 1, "checks": [{"name": "x", "command": ["pytest", "tests/hidden"]}]}),
        encoding="utf-8",
    )
    problems = validate_dataset(out)
    assert any("raw command" in p for p in problems)


def test_validate_missing_manifest(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    problems = validate_dataset(empty)
    assert problems and "missing" in problems[0]
