from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.audit import audit_suite, repair_suite_document, scan_leakage
from codetrials.config import load_suite

_GOLD_TASK = """
  - id: good-task
    title: Fix the failing auth test
    prompt: |
      The session expiry check is wrong; make the failing test in tests/auth pass
      without weakening it. Keep the change scoped to the auth module.
    base_ref: HEAD
    reference_ref: HEAD
    tags: [auth, security]
    allowed_globs: [src/auth/**, tests/auth/**]
    verify:
      - name: auth-tests
        command: [pytest, tests/auth]
        required: true
"""

_NO_VERIFY_TASK = """
  - id: unverifiable
    title: Do something
    prompt: |
      Improve the code somehow in a general way across the project.
    tags: [misc]
"""

_LEAKY_TASK = """
  - id: leaky
    title: Implement helper
    prompt: |
      Implement the helper. The solution is:
      ```python
      def helper():
          return 42
      ```
    base_ref: HEAD
    reference_ref: HEAD
    tags: [util]
    allowed_globs: [src/**]
    verify:
      - name: t
        command: [pytest]
        required: true
"""

_PREAMBLE = """version: "0.1"
name: audit-suite
repo:
  path: .
  default_base_ref: HEAD
agents:
  - name: generic
    adapter: shell
    command_template: [agent, --task-file, "{task_file}"]
tasks:
"""


def _suite(tmp_path: Path, *tasks: str) -> Path:
    path = tmp_path / "suite.yaml"
    path.write_text(_PREAMBLE + "".join(tasks), encoding="utf-8")
    return path


def test_audit_grades_gold_task(tmp_path: Path) -> None:
    report = audit_suite(load_suite(_suite(tmp_path, _GOLD_TASK)))
    grades = {t.task_id: t.grade for t in report.tasks}
    assert grades["good-task"] == "gold"


def test_audit_rejects_task_without_verify(tmp_path: Path) -> None:
    report = audit_suite(load_suite(_suite(tmp_path, _NO_VERIFY_TASK)))
    audit = report.tasks[0]
    assert audit.grade == "rejected"
    assert audit.has_errors
    assert "unverifiable" in report.rejected


def test_leakage_scan_flags_solution_block(tmp_path: Path) -> None:
    hits = scan_leakage(load_suite(_suite(tmp_path, _LEAKY_TASK)))
    categories = {hit.category for hit in hits}
    assert "solution_code_block" in categories or "solution_phrase" in categories


def test_leaky_task_is_rejected(tmp_path: Path) -> None:
    report = audit_suite(load_suite(_suite(tmp_path, _LEAKY_TASK)))
    assert report.tasks[0].grade == "rejected"


def test_repair_drops_rejected_and_tags(tmp_path: Path) -> None:
    import yaml

    path = _suite(tmp_path, _GOLD_TASK, _NO_VERIFY_TASK)
    report = audit_suite(load_suite(path))
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    repaired = repair_suite_document(document, report.rejected)
    tasks = cast("list[dict[str, object]]", repaired["tasks"])
    ids = [task["id"] for task in tasks]
    assert "good-task" in ids
    assert "unverifiable" not in ids
