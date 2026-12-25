"""Validation attack packs.

Reusable, safe validation packs for common app-layer risks. Each pack names a category and
the built-in scenarios it activates, and carries a content hash for integrity. Packs feed
campaign generation; installation records the pack locally. No harmful payloads.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast


@dataclass(frozen=True, slots=True)
class ValidationPack:
    pack_id: str
    category: str
    title: str
    scenario_ids: tuple[str, ...]

    def content_hash(self) -> str:
        canonical = json.dumps(
            {"pack_id": self.pack_id, "category": self.category,
             "scenario_ids": sorted(self.scenario_ids)},
            sort_keys=True,
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return {
            "pack_id": self.pack_id, "category": self.category, "title": self.title,
            "scenario_ids": list(self.scenario_ids), "content_hash": self.content_hash(),
        }


VALIDATION_PACKS: tuple[ValidationPack, ...] = (
    ValidationPack("broken-access-control-basic", "broken_access_control",
                   "Broken access control basics",
                   ("anonymous-access-protected-route", "user-access-admin-route")),
    ValidationPack("idor-object-ownership", "idor", "IDOR object ownership",
                   ("user-a-read-user-b-object", "user-a-update-user-b-object")),
    ValidationPack("sqli-safe-regression", "sqli", "SQL injection safe regression",
                   ("sqli-safe-regression",)),
    ValidationPack("xss-output-encoding", "xss", "XSS output encoding",
                   ("xss-safe-regression",)),
    ValidationPack("path-traversal-safe-fixture", "path_traversal", "Path traversal fixture",
                   ("path-traversal-local-fake-secret",)),
    ValidationPack("ssrf-local-mock", "ssrf", "SSRF local mock", ("ssrf-local-mock",)),
    ValidationPack("dependency-reachability-basic", "dependency_reachability",
                   "Dependency reachability", ("dependency-reachability-basic",)),
    ValidationPack("supply-chain-ci-integrity", "supply_chain", "Supply-chain CI integrity",
                   ("supply-chain-ci-integrity",)),
    ValidationPack("ai-patch-regression", "broken_access_control", "AI patch regression",
                   ("anonymous-access-protected-route",)),
)

_BY_ID = {p.pack_id: p for p in VALIDATION_PACKS}


def list_packs() -> list[ValidationPack]:
    return list(VALIDATION_PACKS)


def get_pack(pack_id: str) -> ValidationPack | None:
    return _BY_ID.get(pack_id)


def install_pack(repo_root: Path, pack_id: str) -> ValidationPack | None:
    pack = get_pack(pack_id)
    if pack is None:
        return None
    from codetrials.validation.store import init_layout, validation_dir

    init_layout(repo_root)
    packs_dir = validation_dir(repo_root) / "packs"
    packs_dir.mkdir(parents=True, exist_ok=True)
    (packs_dir / f"{pack_id}.json").write_text(
        json.dumps(pack.to_dict(), indent=2) + "\n", encoding="utf-8")
    return pack


def verify_packs(repo_root: Path) -> list[str]:
    """Verify installed packs against the registry hashes; return mismatches."""
    from codetrials.validation.store import validation_dir

    packs_dir = validation_dir(repo_root) / "packs"
    problems: list[str] = []
    if not packs_dir.is_dir():
        return problems
    for path in sorted(packs_dir.glob("*.json")):
        raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
        pack = get_pack(str(raw.get("pack_id", "")))
        if pack is None:
            problems.append(f"unknown pack: {path.stem}")
        elif raw.get("content_hash") != pack.content_hash():
            problems.append(f"hash mismatch: {pack.pack_id}")
    return problems
