from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import cast

from typer.testing import CliRunner

from codetrials.cli import app
from tests.git_helpers import create_repository, git

EXAMPLES = Path(__file__).parent.parent / "examples"


def test_demo_compares_good_and_bad_agents_end_to_end(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    shutil.copytree(EXAMPLES, root / "examples")
    git(root, "add", ".")
    git(root, "commit", "-m", "add demo")

    result = CliRunner().invoke(app, ["run", str(root / "examples/demo-suite.yaml")])

    assert result.exit_code == 1
    reports = sorted(root.glob(".codetrials/runs/*/agents/*/*/attempt-*/report.json"))
    assert len(reports) == 2
    payloads = [
        cast(dict[str, object], json.loads(report.read_text(encoding="utf-8")))
        for report in reports
    ]
    by_agent = {str(payload["agent"]): payload for payload in payloads}
    assert by_agent["fake-good"]["status"] == "passed"
    assert cast(dict[str, object], by_agent["fake-good"]["score"])["grade"] == "A"
    assert by_agent["fake-bad"]["status"] == "failed"
    assert cast(dict[str, object], by_agent["fake-bad"]["score"])["grade"] == "F"


def test_multi_agent_suite_ranks_clean_agent_first(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    shutil.copytree(EXAMPLES, root / "examples")
    git(root, "add", ".")
    git(root, "commit", "-m", "add demo")

    result = CliRunner().invoke(
        app, ["run", str(root / "examples/suites/multi-agent-suite.yaml")]
    )

    assert result.exit_code == 1
    suite_report = next(root.glob(".codetrials/runs/*/suite-report.json"))
    payload = cast(
        dict[str, object], json.loads(suite_report.read_text(encoding="utf-8"))
    )
    leaderboard = cast(list[dict[str, object]], payload["leaderboard"])
    reliability = cast(dict[str, object], payload["reliability"])
    trust = cast(dict[str, object], payload["trust"])
    assert leaderboard[0]["agent"] == "fake-good"
    assert leaderboard[0]["recommendation"] == "Best overall"
    assert reliability["profiles"]
    assert trust["profiles"]
    assert trust["recommendations"]
    secret = b"sk-demo-secret-value-1234567890"
    assert all(
        secret not in path.read_bytes()
        for path in (root / ".codetrials").rglob("*")
        if path.is_file()
    )
