from __future__ import annotations

from pathlib import Path

from codetrials.config import load_suite

_BENCHMARK = Path(__file__).resolve().parents[1] / "benchmarks" / "2026-agent-reliability"


def test_benchmark_tasks_yaml_validates() -> None:
    suite = load_suite(_BENCHMARK / "tasks.yaml")
    assert suite.name == "2026-agent-reliability"
    agent_names = {agent.name for agent in suite.agents}
    assert {"fake-good", "fake-risky", "codex", "claude", "openhands"} <= agent_names
    assert suite.tasks


def test_benchmark_folder_has_templates() -> None:
    for name in ("README.md", "methodology.md", "report.md"):
        assert (_BENCHMARK / name).is_file()
    assert (_BENCHMARK / "results").is_dir()
    assert (_BENCHMARK / "screenshots").is_dir()
