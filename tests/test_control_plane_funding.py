from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import cast

import pytest

from codetrials.control_plane import (
    build_proof_pack,
    fundraising_status,
    list_milestones,
    render_acquisition_map,
    render_competitor_comparison,
    update_milestone,
)


def test_competitor_comparison_is_conservative() -> None:
    text = render_competitor_comparison()
    assert "unknown" in text  # competitor capabilities marked unknown, not asserted
    assert "Arcade" in text
    assert "pre-action enforcement" in text


def test_acquisition_map_categories() -> None:
    text = render_acquisition_map()
    assert "AI coding agent vendors" in text
    assert "not a claim that any acquisition" in text


def test_fundraising_defaults_and_update(tmp_path: Path) -> None:
    milestones = list_milestones(tmp_path)
    keys = {m.key for m in milestones}
    assert "runtime-demo-works" in keys
    # Technical demos default to done (verifiable from the repo).
    runtime_demo = next(m for m in milestones if m.key == "runtime-demo-works")
    assert runtime_demo.status == "done"
    updated = update_milestone(tmp_path, "public-benchmark-published", "done")
    assert updated.status == "done"
    status = fundraising_status(tmp_path)
    assert int(cast("int", status["done"])) >= 6


def test_update_rejects_unknown(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        update_milestone(tmp_path, "nope", "done")
    with pytest.raises(ValueError):
        update_milestone(tmp_path, "runtime-demo-works", "maybe")


def test_proof_pack_separates_real_from_narrative(tmp_path: Path) -> None:
    out = build_proof_pack(tmp_path, tmp_path / "proof.zip")
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
        assert "usage-metrics.json" in names
        assert "competitor-comparison.md" in names
        assert "acquisition-map.md" in names
        assert "market-thesis.md" in names
        readme = archive.read("README.md").decode("utf-8")
        usage = json.loads(archive.read("usage-metrics.json").decode("utf-8"))
    assert "never fabricated" in readme
    # Real metrics present (values may be zero/None — that's honest).
    assert "leads" in usage
