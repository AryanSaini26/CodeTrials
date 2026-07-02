# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps task model, classifier, and mining (Phase 3)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.classify import (
    categorize_path,
    classification_explanation,
    classify_task,
    extract_signals,
)
from codetrials.agentops.mine import (
    dedupe_tasks,
    mine_from_git,
    mine_from_github_fixture,
)
from codetrials.agentops.task import (
    build_task,
    find_forbidden_keys,
    task_from_dict,
    validate_task,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "agentops" / "github-history.json"


def _classified(paths, *, title="", labels=(), lines=0):
    signals = extract_signals(tuple(paths), title=title, labels=tuple(labels), total_lines=lines)
    task = build_task(source="fixture", intent_material=title or ",".join(paths),
                      repo_ref_hash="r", signals=signals)
    return classify_task(task)


def test_categorize_path_buckets() -> None:
    assert categorize_path("tests/test_x.py") == "test"
    assert categorize_path("docs/guide.md") == "docs"
    assert categorize_path(".github/workflows/ci.yml") == "ci"
    assert categorize_path("src/auth/login.py") == "auth"
    assert categorize_path("src/payment/checkout.py") == "payment"
    assert categorize_path("infra/terraform/main.tf") == "infra"
    assert categorize_path("requirements.txt") == "dependency"


def test_docs_only_classifies_docs() -> None:
    task = _classified(["README.md", "docs/setup.md"], title="Update docs")
    assert task.task_category == "docs"
    assert task.guardrail_profile == "standard"
    assert task.risk_domain == "standard"


def test_test_only_classifies_test_generation() -> None:
    task = _classified(["tests/test_a.py", "tests/test_b.py"], title="Add tests")
    assert task.task_category == "test_generation"


def test_bugfix_classifies_from_keyword() -> None:
    task = _classified(["src/api/handler.py"], title="Fix crash in handler")
    assert task.task_category in {"bugfix", "backend_api"}


def test_auth_change_is_sensitive_human_required() -> None:
    task = _classified(["src/auth/session.py"], title="Rotate sessions")
    assert task.task_category == "auth_change"
    assert task.risk_domain == "auth"
    assert task.guardrail_profile == "human_required"


def test_payment_change_is_sensitive() -> None:
    task = _classified(["src/payment/checkout.py"], title="Checkout")
    assert task.task_category == "payment_change"
    assert task.guardrail_profile == "human_required"


def test_ci_change_requires_release_assurance() -> None:
    task = _classified([".github/workflows/ci.yml"], title="CI")
    assert task.task_category == "ci_change"
    assert task.guardrail_profile == "release_assurance_required"


def test_dependency_update() -> None:
    task = _classified(["requirements.txt"], title="Bump deps", labels=["dependencies"])
    assert task.task_category == "dependency_update"


def test_unknown_is_conservative_shadow_only() -> None:
    task = _classified([], title="")
    assert task.task_category == "unknown"
    assert task.guardrail_profile == "shadow_only"


def test_complexity_buckets() -> None:
    small = _classified(["src/api/x.py"], title="fix", lines=10)
    big = _classified([f"src/api/f{i}.py" for i in range(9)], title="feature", lines=500)
    assert small.complexity_bucket in {"low", "medium"}
    assert big.complexity_bucket == "high"


def test_mine_from_github_fixture_and_dedupe() -> None:
    tasks = mine_from_github_fixture(_FIX)
    assert len(tasks) == 9
    assert all(task.task_id.startswith("cttask_") for task in tasks)
    # Deduplication is idempotent.
    assert len(dedupe_tasks(tasks + tasks)) == len(tasks)


def test_mine_from_git_smoke() -> None:
    repo = Path(__file__).resolve().parents[1]
    tasks = mine_from_git(repo, since="3650d", limit=5)
    assert isinstance(tasks, list)
    for task in tasks:
        assert task.source == "git_history"
        assert not find_forbidden_keys(task)


def test_public_task_excludes_forbidden_data() -> None:
    tasks = mine_from_github_fixture(_FIX)
    for task in tasks:
        assert find_forbidden_keys(task) == []
        blob = json.dumps(task.to_dict())
        for forbidden in ("checkout.py", "README", "src/auth", ".github", "Rotate"):
            assert forbidden not in blob


def test_validate_and_roundtrip() -> None:
    task = classify_task(mine_from_github_fixture(_FIX)[0])
    assert validate_task(task) == []
    restored = task_from_dict(task.to_dict())
    assert restored.task_id == task.task_id
    assert restored.task_category == task.task_category


def test_explanation_is_public_safe() -> None:
    task = _classified(["src/auth/session.py"], title="Rotate sessions")
    text = classification_explanation(task)
    assert "auth_change" in text
    assert "session.py" not in text
