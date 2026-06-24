from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.benchmark import BenchmarkRegistry, count_tasks


def _write_suite(path: Path, task_ids: list[str]) -> None:
    tasks = "\n".join(f"  - id: {tid}\n    title: {tid}" for tid in task_ids)
    path.write_text(
        f"version: '0.1'\nname: suite\nrepo:\n  path: .\nagents: []\ntasks:\n{tasks}\n",
        encoding="utf-8",
    )


def test_count_tasks(tmp_path: Path) -> None:
    suite = tmp_path / "suite.yaml"
    _write_suite(suite, ["a", "b", "c"])
    assert count_tasks(suite) == 3


def test_register_and_get_latest(tmp_path: Path) -> None:
    suite = tmp_path / "suite.yaml"
    _write_suite(suite, ["a", "b"])
    registry = BenchmarkRegistry(tmp_path)
    registry.register("sec", "1.0", suite, description="security", tags=("security",))
    registry.register("sec", "1.1", suite)
    latest = registry.get("sec")
    assert latest is not None
    assert latest.version == "1.1"
    pinned = registry.get("sec", "1.0")
    assert pinned is not None
    assert pinned.description == "security"
    assert pinned.task_count == 2


def test_register_rejects_duplicate(tmp_path: Path) -> None:
    suite = tmp_path / "suite.yaml"
    _write_suite(suite, ["a"])
    registry = BenchmarkRegistry(tmp_path)
    registry.register("sec", "1.0", suite)
    with pytest.raises(ValueError):
        registry.register("sec", "1.0", suite)


def test_register_rejects_bad_version(tmp_path: Path) -> None:
    suite = tmp_path / "suite.yaml"
    _write_suite(suite, ["a"])
    registry = BenchmarkRegistry(tmp_path)
    with pytest.raises(ValueError):
        registry.register("sec", "v1", suite)


def test_versions_sorted_numerically(tmp_path: Path) -> None:
    suite = tmp_path / "suite.yaml"
    _write_suite(suite, ["a"])
    registry = BenchmarkRegistry(tmp_path)
    registry.register("sec", "1.2", suite)
    registry.register("sec", "1.10", suite)
    registry.register("sec", "1.1", suite)
    versions = [entry.version for entry in registry.versions("sec")]
    assert versions == ["1.1", "1.2", "1.10"]


def test_remove(tmp_path: Path) -> None:
    suite = tmp_path / "suite.yaml"
    _write_suite(suite, ["a"])
    registry = BenchmarkRegistry(tmp_path)
    registry.register("sec", "1.0", suite)
    registry.register("sec", "1.1", suite)
    assert registry.remove("sec", "1.0") == 1
    assert registry.remove("sec") == 1
    assert registry.list_entries() == ()


def test_persistence_across_instances(tmp_path: Path) -> None:
    suite = tmp_path / "suite.yaml"
    _write_suite(suite, ["a"])
    BenchmarkRegistry(tmp_path).register("sec", "1.0", suite)
    reloaded = BenchmarkRegistry(tmp_path)
    assert reloaded.get("sec") is not None
