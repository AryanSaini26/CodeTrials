from __future__ import annotations

from pathlib import Path

from codetrials.onboarding import detect_profile, run_onboarding


def test_detect_python_uv(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "uv.lock").write_text("", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    profile = detect_profile(tmp_path)
    assert profile.language == "python"
    assert profile.package_manager == "uv"
    assert profile.has_tests
    assert profile.test_command == ["uv", "run", "pytest"]


def test_detect_node(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text("{}", encoding="utf-8")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    profile = detect_profile(tmp_path)
    assert profile.language == "node"
    assert profile.package_manager == "npm"
    assert profile.test_command == ["npm", "test"]


def test_detect_repo_without_tests(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    profile = detect_profile(tmp_path)
    assert profile.has_tests is False


def test_onboarding_writes_files(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    profile = detect_profile(tmp_path)
    result = run_onboarding(tmp_path, agents=("claude", "codex"), profile=profile)
    assert (tmp_path / "codetrials.yaml").is_file()
    assert (tmp_path / "codetrials.policy.yaml").is_file()
    assert (tmp_path / "suites" / "first-eval.yaml").is_file()
    assert (tmp_path / ".github" / "workflows" / "codetrials.yml").is_file()
    assert len(result.written) == 4
    suite = (tmp_path / "suites" / "first-eval.yaml").read_text(encoding="utf-8")
    assert "claude" in suite and "codex" in suite


def test_onboarding_does_not_overwrite(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "codetrials.yaml").write_text("existing", encoding="utf-8")
    profile = detect_profile(tmp_path)
    result = run_onboarding(tmp_path, profile=profile)
    assert any("codetrials.yaml" in s for s in result.skipped)
    assert (tmp_path / "codetrials.yaml").read_text(encoding="utf-8") == "existing"


def test_onboarding_force_overwrites(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "codetrials.yaml").write_text("existing", encoding="utf-8")
    profile = detect_profile(tmp_path)
    run_onboarding(tmp_path, profile=profile, force=True)
    assert (tmp_path / "codetrials.yaml").read_text(encoding="utf-8") != "existing"


def test_generated_suite_validates(tmp_path: Path) -> None:
    from codetrials.config import load_suite

    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    profile = detect_profile(tmp_path)
    run_onboarding(tmp_path, agents=("claude",), profile=profile)
    suite = load_suite(tmp_path / "suites" / "first-eval.yaml")
    assert suite.tasks
    assert suite.agents
