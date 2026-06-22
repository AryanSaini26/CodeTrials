from codetrials.git.diff import ChangedFile, DiffResult
from codetrials.risk import evaluate_findings
from codetrials.schemas import ExpectationsConfig, TaskConfig
from codetrials.schemas.suite import RiskPolicyConfig


def test_flags_dependency_ci_deleted_test_and_large_change() -> None:
    diff = DiffResult(
        patch="",
        files=("uv.lock", ".github/workflows/ci.yml", "tests/test_old.py"),
        lines_added=80,
        lines_deleted=30,
        binary_files=0,
        changes=(
            ChangedFile("uv.lock", "modified"),
            ChangedFile(".github/workflows/ci.yml", "modified"),
            ChangedFile("tests/test_old.py", "deleted"),
        ),
    )
    task = TaskConfig(
        id="task",
        title="Task",
        prompt="Fix",
        expectations=ExpectationsConfig(max_lines_changed=100),
    )
    findings = evaluate_findings(task, diff, (), RiskPolicyConfig())
    categories = {finding.category for finding in findings}

    expected = {"dependency_change", "ci_workflow_change", "test_deletion", "large_change"}
    assert expected <= categories
    assert next(f for f in findings if f.category == "test_deletion").blocking
