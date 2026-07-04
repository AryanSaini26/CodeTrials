# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Skillchain CLI runs the north-star flow end to end."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from codetrials.workgraph.demo_fixture import build_demo_fixture
from codetrials.workgraph.playbook import compile_playbook

_REPO_ROOT = Path(__file__).resolve().parents[1]
_CLI = str(Path(sys.executable).parent / "codetrials")


def _run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([_CLI, *args], cwd=cwd, capture_output=True, text=True, check=False)


def _git_init(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                    "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init"],
                   cwd=tmp_path, check=True)


def _compatible_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "demo-service"
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (repo / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    return repo


def test_skillchain_cli_flow(tmp_path: Path) -> None:
    _git_init(tmp_path)
    playbook = compile_playbook(build_demo_fixture("backend-feature-workflow").artifacts)
    (tmp_path / "playbook.yaml").write_text(playbook.to_yaml(), encoding="utf-8")
    repo = _compatible_repo(tmp_path)

    assert _run(tmp_path, "skillchain", "init").returncode == 0
    assert _run(tmp_path, "skillchain", "package", "create", "--from-playbook", "playbook.yaml",
                "--name", "billing-limits", "--out", "billing-limits.ctskill").returncode == 0
    assert _run(tmp_path, "skillchain", "conformance", "check",
                "billing-limits.ctskill").returncode == 0
    assert _run(tmp_path, "skillchain", "scan", "check",
                "billing-limits.ctskill").returncode == 0
    assert _run(tmp_path, "skillchain", "sbom", "generate",
                "billing-limits.ctskill").returncode == 0
    assert _run(tmp_path, "skillchain", "sign", "billing-limits.ctskill",
                "--out", "sig.json").returncode == 0
    assert _run(tmp_path, "skillchain", "verify", "billing-limits.ctskill",
                "--signature", "sig.json").returncode == 0
    assert _run(tmp_path, "skillchain", "registry", "publish", "billing-limits.ctskill",
                "--registry", "reg", "--confirm").returncode == 0
    assert _run(tmp_path, "skillchain", "install", "billing-limits", "--registry", "reg",
                "--repo", str(repo), "--dry-run").returncode == 0
    confirmed = _run(tmp_path, "skillchain", "install", "billing-limits", "--registry", "reg",
                     "--repo", str(repo), "--confirm", "--no-dry-run")
    assert confirmed.returncode == 0
    assert (repo / ".codetrials" / "skills" / "billing-limits" / "playbook.yaml").is_file()


def test_skillchain_benchmark_cli(tmp_path: Path) -> None:
    _git_init(tmp_path)
    result = _run(tmp_path, "skillchain-benchmark", "run", "all")
    assert result.returncode == 0
