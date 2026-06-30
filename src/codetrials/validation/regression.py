"""Security regression pack generator.

Turns validated exploit paths from a run into a reusable regression pack: the scenarios that
reproduced a vulnerability, their expected secure results, and links to the validation proof.
Re-running the pack after a patch confirms the exploit no longer reproduces; a failure blocks
the PR gate. Packs are public-safe and contain no harmful payloads.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.validation.store import load_record


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class RegressionPack:
    pack_id: str
    run_id: str
    scenario_ids: tuple[str, ...]
    expected_results: dict[str, str]
    created_at: str

    def to_manifest(self) -> dict[str, object]:
        return {
            "pack_id": self.pack_id, "run_id": self.run_id,
            "scenario_ids": list(self.scenario_ids),
            "scenario_count": len(self.scenario_ids), "created_at": self.created_at,
        }


def build_regression_pack(repo_root: Path, run_id: str) -> RegressionPack | None:
    run = load_record(repo_root, "runs", run_id)
    if not isinstance(run, dict):
        return None
    results = cast("list[dict[str, object]]", cast("dict[str, object]", run).get("results", []))
    validated = [r for r in results if r.get("status") == "validated"]
    scenario_ids = tuple(str(r.get("scenario_id")) for r in validated)
    # The expected SECURE result is the negation of the validated exploit: it must be denied.
    expected = {str(r.get("scenario_id")): "denied" for r in validated}
    actual_run_id = str(cast("dict[str, object]", run).get("run_id", run_id))
    return RegressionPack(
        pack_id=f"ctregpack_{_sha(actual_run_id)[:12]}", run_id=actual_run_id,
        scenario_ids=scenario_ids, expected_results=expected,
        created_at=datetime.now(UTC).isoformat(),
    )


def write_regression_pack(repo_root: Path, pack: RegressionPack, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "scenarios").mkdir(exist_ok=True)
    (out_dir / "manifest.json").write_text(
        json.dumps(pack.to_manifest(), indent=2) + "\n", encoding="utf-8")
    (out_dir / "expected-results.json").write_text(
        json.dumps(pack.expected_results, indent=2) + "\n", encoding="utf-8")
    proof = load_record(repo_root, "proofs", "latest")
    (out_dir / "proof-links.json").write_text(
        json.dumps({"validation_proof": proof if isinstance(proof, dict) else None,
                    "run_id": pack.run_id}, indent=2) + "\n", encoding="utf-8")
    for scenario_id in pack.scenario_ids:
        (out_dir / "scenarios" / f"{scenario_id}.json").write_text(
            json.dumps({"scenario_id": scenario_id, "expected": "denied"}, indent=2) + "\n",
            encoding="utf-8")
    (out_dir / "README.md").write_text(
        f"# Security regression pack {pack.pack_id}\n\n"
        f"Generated from validation run {pack.run_id}.\n\n"
        "Each scenario reproduced a vulnerability; after a correct fix it must be **denied**.\n"
        "A failure (the exploit reproduces again) blocks the PR gate.\n\n"
        "_Public-safe: categories and hashes only; no harmful payloads._\n",
        encoding="utf-8")
    from codetrials.validation.store import init_layout, save_record

    init_layout(repo_root)
    save_record(repo_root, "regression-packs", pack.pack_id, pack.to_manifest())
    return out_dir


@dataclass(frozen=True, slots=True)
class RegressionResult:
    pack_id: str
    passed: bool
    failures: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"pack_id": self.pack_id, "passed": self.passed,
                "failures": list(self.failures)}


def run_regression_pack(repo_root: Path, pack_id: str) -> RegressionResult:
    """Re-evaluate the pack's scenarios; a scenario still validating is a failure."""
    from codetrials.appsec_twin.store import load_latest
    from codetrials.validation.campaign import _builtin_scenarios
    from codetrials.validation.store import load_record as load_pack
    from codetrials.validation.validators import evaluate_scenario

    manifest = load_pack(repo_root, "regression-packs", pack_id)
    if not isinstance(manifest, dict):
        return RegressionResult(pack_id, False, ("pack not found",))
    scenario_ids = set(cast("list[str]", cast("dict[str, object]", manifest).get(
        "scenario_ids", [])))
    library = _builtin_scenarios()
    failures: list[str] = []
    _ = load_latest  # twin state informs evaluation via repo_root
    for scenarios in library.values():
        for scenario in scenarios:
            if scenario.id not in scenario_ids:
                continue
            result = evaluate_scenario(repo_root, scenario)
            if result.status == "validated":
                failures.append(scenario.id)
    return RegressionResult(pack_id, not failures, tuple(failures))


def verify_regression_pack(out_dir: Path) -> bool:
    manifest = out_dir / "manifest.json"
    expected = out_dir / "expected-results.json"
    return manifest.is_file() and expected.is_file() and (out_dir / "README.md").is_file()
