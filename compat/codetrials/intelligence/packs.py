"""Signed policy/probe/attack packs and safe apply/rollback.

A pack bundles the recommended mitigations for one or more advisories — policy
rules, probe packs, attack packs — as plain text files. Packs are signed with
HMAC-SHA256. Applying a pack never overwrites a local file without first backing it
up, and every apply records a manifest so it can be rolled back. Dry-run shows the
exact changes before anything is written.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.intelligence.advisories import Advisory

_KEY_ENV = "CODETRIALS_INTELLIGENCE_KEY"
_DEFAULT_KEY = "codetrials-local-intelligence-key"
PACK_DATE = "2026-07"


class PackError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Pack:
    pack_id: str
    version: str
    type: str
    requires_codetrials: str
    advisory_ids: tuple[str, ...]
    contents: dict[str, str]  # relative path -> file text
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data: dict[str, object] = {
            "pack_id": self.pack_id,
            "version": self.version,
            "type": self.type,
            "requires_codetrials": self.requires_codetrials,
            "advisory_ids": list(self.advisory_ids),
            "contents": dict(self.contents),
        }
        if with_signature:
            data["signature"] = self.signature
        return data


@dataclass(frozen=True, slots=True)
class PackChange:
    path: str
    action: str  # create | modify | unchanged


@dataclass(frozen=True, slots=True)
class PackApplyResult:
    pack_id: str
    dry_run: bool
    changes: tuple[PackChange, ...]
    backup_dir: str | None = None
    applied_paths: tuple[str, ...] = field(default_factory=tuple)


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sign(pack: Pack) -> str:
    canonical = json.dumps(pack.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def sign_pack(pack: Pack) -> Pack:
    from dataclasses import replace

    return replace(pack, signature=_sign(pack))


def verify_pack(pack: Pack) -> bool:
    if not pack.signature:
        return False
    return hmac.compare_digest(_sign(pack), pack.signature)


def _slug(advisory: Advisory) -> str:
    for group in (advisory.recommended_attack_packs, advisory.recommended_probe_packs,
                  advisory.recommended_policy_rules):
        if group:
            return group[0]
    return advisory.id.lower()


def pack_id_for(advisory: Advisory) -> str:
    return f"agent-{_slug(advisory)}-{PACK_DATE}"


def pack_from_advisory(advisory: Advisory) -> Pack:
    """Build a signed pack bundling the advisory's recommended mitigations."""
    policy_yaml = "rules:\n" + "".join(
        f"  - id: {rule}\n    action: block\n" for rule in advisory.recommended_policy_rules
    )
    probes_yaml = "probes:\n" + "".join(
        f"  - pack: {probe}\n" for probe in advisory.recommended_probe_packs
    )
    readme = (
        f"# Pack {pack_id_for(advisory)}\n\n"
        f"Mitigations for advisory {advisory.id}: {advisory.title}.\n"
        f"Severity {advisory.severity}, confidence {advisory.confidence}.\n\n"
        "Derived from aggregate intelligence; contains no source code.\n"
    )
    pack = Pack(
        pack_id=pack_id_for(advisory),
        version="1.0.0",
        type="policy_probe_bundle",
        requires_codetrials=">=1.0.0",
        advisory_ids=(advisory.id,),
        contents={"policy.yaml": policy_yaml, "probes.yaml": probes_yaml, "README.md": readme},
    )
    return sign_pack(pack)


def build_packs(advisories: list[Advisory]) -> list[Pack]:
    packs: dict[str, Pack] = {}
    for advisory in advisories:
        pack = pack_from_advisory(advisory)
        packs[pack.pack_id] = pack
    return list(packs.values())


def pack_from_dict(item: dict[str, object]) -> Pack:
    return Pack(
        pack_id=str(item["pack_id"]),
        version=str(item["version"]),
        type=str(item["type"]),
        requires_codetrials=str(item["requires_codetrials"]),
        advisory_ids=tuple(cast("list[str]", item["advisory_ids"])),
        contents=cast("dict[str, str]", item["contents"]),
        signature=str(item.get("signature", "")),
    )


# --- Apply / rollback -----------------------------------------------------------

def _install_root(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "installed"


def _target_dir(repo_root: Path, pack_id: str) -> Path:
    return _install_root(repo_root) / pack_id


def plan_apply(repo_root: Path, pack: Pack) -> PackApplyResult:
    return apply_pack(repo_root, pack, dry_run=True)


def apply_pack(repo_root: Path, pack: Pack, *, dry_run: bool = True) -> PackApplyResult:
    """Apply a pack into its install directory, backing up any modified files."""
    if not verify_pack(pack):
        raise PackError(f"pack {pack.pack_id} failed signature verification")
    target = _target_dir(repo_root, pack.pack_id)
    changes: list[PackChange] = []
    for rel, text in sorted(pack.contents.items()):
        path = target / rel
        if not path.exists():
            changes.append(PackChange(rel, "create"))
        elif path.read_text(encoding="utf-8") != text:
            changes.append(PackChange(rel, "modify"))
        else:
            changes.append(PackChange(rel, "unchanged"))

    if dry_run:
        return PackApplyResult(pack.pack_id, dry_run=True, changes=tuple(changes))

    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    backup_dir = target / ".backups" / timestamp
    applied: list[str] = []
    manifest: dict[str, object] = {
        "pack_id": pack.pack_id, "applied_at": datetime.now(UTC).isoformat(),
        "backup_dir": str(backup_dir), "created": [], "modified": [],
    }
    for rel, text in sorted(pack.contents.items()):
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.read_text(encoding="utf-8") != text:
            backup_dir.mkdir(parents=True, exist_ok=True)
            (backup_dir / rel).parent.mkdir(parents=True, exist_ok=True)
            (backup_dir / rel).write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            cast("list[str]", manifest["modified"]).append(rel)
        elif not path.exists():
            cast("list[str]", manifest["created"]).append(rel)
        path.write_text(text, encoding="utf-8")
        applied.append(rel)
    (target / "install-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return PackApplyResult(
        pack.pack_id, dry_run=False, changes=tuple(changes),
        backup_dir=str(backup_dir), applied_paths=tuple(applied),
    )


def rollback_pack(repo_root: Path, pack_id: str) -> list[str]:
    """Roll back an applied pack: restore backups and remove created files."""
    target = _target_dir(repo_root, pack_id)
    manifest_path = target / "install-manifest.json"
    if not manifest_path.is_file():
        raise PackError(f"no install manifest for pack {pack_id}")
    manifest = cast("dict[str, object]", json.loads(manifest_path.read_text(encoding="utf-8")))
    restored: list[str] = []
    backup_dir = Path(str(manifest["backup_dir"]))
    for rel in cast("list[str]", manifest.get("modified", [])):
        backup = backup_dir / rel
        if backup.is_file():
            (target / rel).write_text(backup.read_text(encoding="utf-8"), encoding="utf-8")
            restored.append(rel)
    for rel in cast("list[str]", manifest.get("created", [])):
        path = target / rel
        if path.is_file():
            path.unlink()
            restored.append(rel)
    manifest_path.unlink()
    return restored


def is_applied(repo_root: Path, pack_id: str) -> bool:
    return (_target_dir(repo_root, pack_id) / "install-manifest.json").is_file()


def installed_packs(repo_root: Path) -> list[str]:
    root = _install_root(repo_root)
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if (p / "install-manifest.json").is_file())


def requires_satisfied(pack: Pack) -> bool:
    """Check the running CodeTrials version satisfies the pack's `>=X.Y.Z` requirement."""
    requirement = pack.requires_codetrials.strip()
    if not requirement.startswith(">="):
        return True
    wanted = requirement[2:].strip()
    current = tuple(int(p) for p in __version__.split(".")[:3] if p.isdigit())
    needed = tuple(int(p) for p in wanted.split(".")[:3] if p.isdigit())
    return current >= needed
