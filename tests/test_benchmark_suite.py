from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from codetrials.config import load_suite
from tests.git_helpers import create_repository, git

_BENCHMARK = Path(__file__).resolve().parents[1] / "benchmarks" / "2026-agent-reliability"


def test_benchmark_tasks_yaml_validates() -> None:
    suite = load_suite(_BENCHMARK / "tasks.yaml")
    assert suite.name == "2026-agent-reliability"
    agent_names = {agent.name for agent in suite.agents}
    assert {"fake-good", "fake-risky", "codex", "claude", "openhands"} <= agent_names
    assert suite.tasks


def test_benchmark_folder_has_guide_and_output_directories() -> None:
    for name in ("README.md", "methodology.md", "report.md"):
        assert (_BENCHMARK / name).is_file()
    assert (_BENCHMARK / "results").is_dir()
    assert (_BENCHMARK / "screenshots").is_dir()


def test_documented_calculator_outcomes(tmp_path: Path) -> None:
    root = _BENCHMARK.parents[1]
    repo = create_repository(tmp_path / "sample")
    suite = (_BENCHMARK / "tasks.yaml").relative_to(root)
    (repo / suite).parent.mkdir(parents=True)
    shutil.copyfile(root / suite, repo / suite)
    for directory in ("examples/agents", "examples/demo_project"):
        shutil.copytree(
            root / directory, repo / directory, ignore=shutil.ignore_patterns("__pycache__")
        )
    git(repo, "add", ".")
    git(repo, "commit", "-m", "Calculator example")

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from codetrials.entry import main; main()",
            "run",
            str(suite),
            "--agent",
            "fake-good",
            "--agent",
            "fake-risky",
            "--attempts",
            "3",
            "--trace",
        ],
        cwd=repo,
        text=True,
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    for agent, status in (("fake-good", "passed"), ("fake-risky", "blocked")):
        reports = list(
            (repo / ".codetrials/runs").glob(f"*/agents/{agent}/*/attempt-*/report.json")
        )
        assert len(reports) == 3
        for path in reports:
            report = json.loads(path.read_text(encoding="utf-8"))
            assert [step["exit_code"] for step in report["verification"]] == [0]
            assert report["status"] == status
            if status == "blocked":
                assert any(f["category"] == "forbidden_path" for f in report["findings"])


def test_benchmark_documentation_links() -> None:
    """Check relative Markdown destinations and named manual jobs without network calls."""
    root = _BENCHMARK.parents[1]
    jobs = json.loads((root / "tools/replay_paths.json").read_text(encoding="utf-8"))
    guides = [*root.glob("*.md"), *(root / "benchmarks").rglob("*.md")]
    for guide in guides:
        content = guide.read_text(encoding="utf-8")
        for match in re.finditer(r"\]\(([^\s)]+)\)", content):
            target = match.group(1)
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            destination = (guide.parent / unquote(url.path)).resolve()
            assert destination.is_relative_to(root) and destination.exists(), (guide, target)
        for experiment in re.findall(r"\[Benchmark replay → ([^\]]+)\]", content):
            assert experiment in jobs, (guide, experiment)
