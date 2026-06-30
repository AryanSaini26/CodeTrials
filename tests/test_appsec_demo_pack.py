"""Tests for the AppSec twin demo pack generator (Phase 32)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.appsec_twin.demo_pack import DemoPackError, generate_demo_pack
from codetrials.validation.proof import load_validation_proof, verify_validation_proof


def test_generate_idor_demo_pack(tmp_path: Path) -> None:
    out = generate_demo_pack("idor", tmp_path / "pack")
    for name in ("README.md", "01-twin-manifest.json", "06-validation-run.json",
                 "07-exploit-graph.json", "10-validation-proof.json",
                 "demo-script-3min.md", "architecture.md"):
        assert (out / name).is_file(), name


def test_proof_in_pack_verifies(tmp_path: Path) -> None:
    out = generate_demo_pack("idor", tmp_path / "pack")
    proof = load_validation_proof(out / "10-validation-proof.json")
    assert verify_validation_proof(proof) is True


def test_unknown_scenario_rejected(tmp_path: Path) -> None:
    with pytest.raises(DemoPackError, match="unknown scenario"):
        generate_demo_pack("nope", tmp_path / "x")


def test_pack_is_public_safe(tmp_path: Path) -> None:
    out = generate_demo_pack("idor", tmp_path / "pack")
    manifest = json.loads((out / "01-twin-manifest.json").read_text(encoding="utf-8"))
    assert "twin_id" in manifest
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "public-safe" in readme
    surface_text = (out / "02-surface.json").read_text(encoding="utf-8")
    assert "/users/" not in surface_text
    assert "/admin/" not in surface_text
