"""Partner workspace lifecycle for concierge/private benchmark engagements."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

_SAFE_NAME = re.compile(r"\A[a-z0-9][a-z0-9-]{0,48}\Z")


@dataclass(frozen=True, slots=True)
class PartnerWorkspace:
    name: str
    directory: Path
    created_at: str


def _partners_root(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "partners"


def init_partner(repo_root: Path, name: str) -> PartnerWorkspace:
    """Create a partner workspace directory and config."""
    if not _SAFE_NAME.match(name):
        raise ValueError(f"partner name {name!r} must be lowercase letters, digits, and dashes")
    directory = _partners_root(repo_root) / name
    directory.mkdir(parents=True, exist_ok=True)
    created_at = datetime.now(UTC).isoformat()
    config = directory / "partner.json"
    if not config.is_file():
        config.write_text(
            json.dumps({"name": name, "created_at": created_at}, indent=2), encoding="utf-8"
        )
        created = created_at
    else:
        created = _read_created(config)
    (directory / "REPO-INFO.md").write_text(collect_repo_info_template(name), encoding="utf-8")
    return PartnerWorkspace(name=name, directory=directory, created_at=created)


def load_partner(repo_root: Path, name: str) -> PartnerWorkspace | None:
    directory = _partners_root(repo_root) / name
    config = directory / "partner.json"
    if not config.is_file():
        return None
    return PartnerWorkspace(name=name, directory=directory, created_at=_read_created(config))


def collect_repo_info_template(name: str) -> str:
    """Return a checklist the partner fills in before a benchmark run."""
    return (
        f"# Repository intake — {name}\n\n"
        "Fill this in before the benchmark run.\n\n"
        "- [ ] Which agents do you use? (Claude Code, Codex, Copilot, Cursor, Devin, …)\n"
        "- [ ] Primary languages/frameworks\n"
        "- [ ] Repos/paths most important to evaluate\n"
        "- [ ] Security-sensitive areas (auth, payments, infra)\n"
        "- [ ] Test command(s)\n"
        "- [ ] Risk tolerance (permissive / standard / security-sensitive)\n"
        "- [ ] Any agents that must be blocked from sensitive code\n"
    )


def delivery_checklist() -> str:
    """Return the private-benchmark delivery checklist."""
    return (
        "Delivery checklist:\n"
        "- [ ] Suite audited (gold/silver) and leakage-scanned\n"
        "- [ ] 20+ tasks, 3+ agents, 3 attempts each\n"
        "- [ ] Ran under hardened-docker with policy applied\n"
        "- [ ] Public and hidden checks present\n"
        "- [ ] Evidence built and verified\n"
        "- [ ] Report: safest agent named, recommendations specific\n"
        "- [ ] 30-day rollout plan included\n"
        "- [ ] Anonymized export reviewed (no repo names, paths, secrets)\n"
        "- [ ] Walkthrough call booked\n"
    )


def _read_created(config: Path) -> str:
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return ""
    if not isinstance(data, dict):
        return ""
    return str(cast("dict[str, object]", data).get("created_at", ""))
