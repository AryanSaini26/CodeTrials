from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

from codetrials.benchmark import BenchmarkRegistry, CampaignStore
from codetrials.benchmark.persistence import replace_text


def _worker(item: tuple[Path, int]) -> int:
    root, i = item
    registry = BenchmarkRegistry(root)
    try:
        registry.register("suite", f"1.{i}", root / "suite.yaml")
    except ValueError as exc:
        if "already registered" not in str(exc):
            raise
        return 0
    CampaignStore(root).add_result("trial", f"run-{i}")
    return 1


def test_concurrent_writers_keep_every_result_once(tmp_path: Path) -> None:
    (tmp_path / "suite.yaml").write_text("tasks: []")
    campaigns = CampaignStore(tmp_path)
    campaigns.create("trial")
    with ProcessPoolExecutor(max_workers=4) as pool:
        winners = list(pool.map(_worker, [(tmp_path, i % 16) for i in range(32)]))
    assert sum(winners) == 16
    assert len(BenchmarkRegistry(tmp_path).versions("suite")) == 16
    campaign = campaigns.load("trial")
    assert campaign and sorted(campaign.results) == sorted(f"run-{i}" for i in range(16))


@pytest.mark.parametrize("fault", ["replace", "fsync"])
def test_failure_keeps_last_complete_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    def fail(*args: object) -> None:
        raise OSError("write interrupted")

    destination = tmp_path / "report.json"
    replace_text(destination, "first")
    with monkeypatch.context() as patch:
        patch.setattr(os, fault, fail)
        with pytest.raises(OSError, match="interrupted"):
            replace_text(destination, "second")
    assert list(tmp_path.iterdir()) == [destination]
    assert destination.read_text() == "first"
    replace_text(destination, "third")
    assert destination.read_text() == "third"


@pytest.mark.parametrize("data", ["{}", "[0]", "[{}]", "["])
def test_damaged_registry_is_never_replaced(tmp_path: Path, data: str) -> None:
    registry = BenchmarkRegistry(tmp_path)
    registry.path.write_text(data)
    with pytest.raises(ValueError):
        registry.register("suite", "1.0", tmp_path / "suite.yaml")
    assert registry.path.read_text() == data


def test_invalid_campaign_cannot_lose_prior_runs(tmp_path: Path) -> None:
    store = CampaignStore(tmp_path)
    store.create("trial")
    path = store.root / "trial" / "campaign.json"
    data = '{"name":"trial","results":["run-1",null]}'
    path.write_text(data)
    with pytest.raises(ValueError, match="results"):
        store.add_result("trial", "run-2")
    assert path.read_text() == data
