from pathlib import Path

import pytest

from codetrials.config import ConfigError, load_suite
from codetrials.schemas import TaskConfig

FIXTURES = Path(__file__).parent / "fixtures"


def test_loads_valid_suite() -> None:
    suite = load_suite(FIXTURES / "valid-suite.yaml")

    assert suite.name == "validation-fixture"
    assert suite.defaults.timeout_seconds == 60
    assert suite.tasks[0].id == "example"


def test_interpolates_environment_variables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CODETRIALS_REPO", "project")
    content = (FIXTURES / "valid-suite.yaml").read_text(encoding="utf-8")
    suite_path = tmp_path / "suite.yaml"
    suite_path.write_text(content.replace("path: .", "path: ${CODETRIALS_REPO}"), encoding="utf-8")

    assert load_suite(suite_path).repo.path == "project"


def test_reports_missing_environment_variable(tmp_path: Path) -> None:
    suite_path = tmp_path / "suite.yaml"
    suite_path.write_text("name: ${NOT_SET}", encoding="utf-8")

    with pytest.raises(ConfigError, match="NOT_SET"):
        load_suite(suite_path)


def test_rejects_duplicate_inherited_verification_name(tmp_path: Path) -> None:
    content = (FIXTURES / "valid-suite.yaml").read_text(encoding="utf-8")
    suite_path = tmp_path / "suite.yaml"
    suite_path.write_text(content.replace("name: tests", "name: lint"), encoding="utf-8")

    with pytest.raises(ConfigError, match="duplicate verification name"):
        load_suite(suite_path)


def test_task_tags_are_optional_normalized_and_unique() -> None:
    task = TaskConfig(id="task", title="Task", prompt="Fix", tags=[" bugfix ", "auth"])
    assert task.tags == ["bugfix", "auth"]

    with pytest.raises(ValueError, match="duplicate task tag"):
        TaskConfig(id="task", title="Task", prompt="Fix", tags=["bugfix", "bugfix"])
