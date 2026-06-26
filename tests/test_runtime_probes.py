from __future__ import annotations

from pathlib import Path

from codetrials.runtime.probes import PROBE_TYPES, ProbeStore


def test_generate_creates_untrusted_probes(tmp_path: Path) -> None:
    probes = ProbeStore(tmp_path).generate("TASK-1")
    assert len(probes) == len(PROBE_TYPES)
    assert all(p.status == "untrusted" for p in probes)
    assert {p.probe_type for p in probes} == set(PROBE_TYPES)


def test_validate_promotes_and_rejects(tmp_path: Path) -> None:
    store = ProbeStore(tmp_path)
    store.generate("TASK-2")
    summary = store.validate("TASK-2", min_confidence=0.55)
    assert summary["validated"] + summary["rejected"] == len(PROBE_TYPES)
    assert summary["promoted"] == summary["validated"]
    # No probe remains untrusted.
    assert all(p.status in ("promoted", "rejected") for p in store.list("TASK-2"))


def test_only_promoted_probes_are_trusted(tmp_path: Path) -> None:
    store = ProbeStore(tmp_path)
    store.generate("TASK-3")
    store.validate("TASK-3")
    promoted = store.promoted("TASK-3")
    assert all(p.status == "promoted" for p in promoted)


def test_high_threshold_rejects_all(tmp_path: Path) -> None:
    store = ProbeStore(tmp_path)
    store.generate("TASK-4")
    summary = store.validate("TASK-4", min_confidence=2.0)
    assert summary["promoted"] == 0
    assert summary["rejected"] == len(PROBE_TYPES)
