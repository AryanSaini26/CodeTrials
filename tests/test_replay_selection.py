import json
from pathlib import Path

import pytest
from tools.select_replays import select

ROOT = Path(__file__).resolve().parents[1]


def test_no_model_replays_for_unrelated_changes() -> None:
    assert select("pull_request", ["README.md", "src/codetrials/entry.py"]) == []
    assert select("main", ["benchmarks/paired/repair.py"]) == []
    assert set(select("pull_request", ["benchmarks/paired/repair.py"])) == {
        "paired",
        "scoped",
        "structured",
    }
    assert "behavior" in select("main", ["benchmarks/paired/x-results.json"])
    assert "behavior" not in select("main", ["benchmarks/paired/sub/x-results.json"])
    assert select("qa/repository-transfer", ["README.md"]) == ["repository-transfer"]


def test_all_replays_remain_selectable() -> None:
    workflow = (ROOT / ".github/workflows/benchmark-replay.yml").read_text()
    for key in json.loads((ROOT / "tools/replay_paths.json").read_text()):
        assert select("workflow_dispatch", [], key) == [key]
        assert f"          - {key}\n" in workflow
        assert f"contains(fromJSON(needs.select.outputs.jobs), '{key}')" in workflow
    with pytest.raises(ValueError):
        select("workflow_dispatch", [], "unknown")
