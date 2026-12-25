"""Signed intelligence update feed.

A feed lists the signed advisories and packs available to a deployment. It can be
read from a local file (offline/self-hosted) or a directory acting as a simple
file-based server. `update` fetches the feed, verifies every signature, and reports
what is new — without applying anything. Applying packs is an explicit, separate,
confirmable step (see :mod:`codetrials.intelligence.packs`).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.intelligence.advisories import (
    Advisory,
    advisory_from_dict,
    advisory_to_dict_list,
    build_advisories,
    seed_advisories,
    verify_advisory,
)
from codetrials.intelligence.fingerprints import load_fingerprints
from codetrials.intelligence.packs import Pack, build_packs, pack_from_dict, verify_pack

FEED_VERSION = "1.0"


class FeedError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class IntelligenceFeed:
    feed_version: str
    generated_at: str
    advisories: tuple[Advisory, ...]
    packs: tuple[Pack, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "feed_version": self.feed_version,
            "generated_at": self.generated_at,
            "advisories": advisory_to_dict_list(list(self.advisories)),
            "packs": [p.to_dict() for p in self.packs],
        }


@dataclass(frozen=True, slots=True)
class UpdateResult:
    new_advisories: tuple[str, ...]
    new_packs: tuple[str, ...]
    verified: bool
    problems: tuple[str, ...]


def build_feed(repo_root: Path | None = None) -> IntelligenceFeed:
    """Build the local feed from seed advisories plus any locally derived ones."""
    fingerprints = load_fingerprints(repo_root) if repo_root is not None else []
    advisories = build_advisories(fingerprints) if fingerprints else seed_advisories()
    packs = build_packs(advisories)
    return IntelligenceFeed(
        feed_version=FEED_VERSION,
        generated_at=datetime.now(UTC).isoformat(),
        advisories=tuple(advisories),
        packs=tuple(packs),
    )


def write_feed(path: Path, feed: IntelligenceFeed) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(feed.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path


def load_feed(source: Path) -> IntelligenceFeed:
    """Load a feed from a JSON file or a directory containing ``feed.json``."""
    path = source / "feed.json" if source.is_dir() else source
    if not path.is_file():
        raise FeedError(f"no feed at {path}")
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    advisories = tuple(
        advisory_from_dict(item)
        for item in cast("list[dict[str, object]]", raw.get("advisories", []))
    )
    packs = tuple(
        pack_from_dict(item) for item in cast("list[dict[str, object]]", raw.get("packs", []))
    )
    return IntelligenceFeed(
        feed_version=str(raw.get("feed_version", FEED_VERSION)),
        generated_at=str(raw.get("generated_at", "")),
        advisories=advisories,
        packs=packs,
    )


def verify_feed(feed: IntelligenceFeed) -> list[str]:
    """Return a list of signature problems; empty means everything verifies."""
    problems: list[str] = []
    for advisory in feed.advisories:
        if not verify_advisory(advisory):
            problems.append(f"advisory {advisory.id} signature invalid")
    for pack in feed.packs:
        if not verify_pack(pack):
            problems.append(f"pack {pack.pack_id} signature invalid")
    return problems


def diff_feed(feed: IntelligenceFeed, *, known_advisories: set[str],
              known_packs: set[str]) -> UpdateResult:
    problems = verify_feed(feed)
    new_advisories = tuple(a.id for a in feed.advisories if a.id not in known_advisories)
    new_packs = tuple(p.pack_id for p in feed.packs if p.pack_id not in known_packs)
    return UpdateResult(
        new_advisories=new_advisories,
        new_packs=new_packs,
        verified=not problems,
        problems=tuple(problems),
    )


def get_pack(feed: IntelligenceFeed, pack_id: str) -> Pack | None:
    return next((p for p in feed.packs if p.pack_id == pack_id), None)
