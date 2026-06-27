"""Local-only intelligence tenant.

Some enterprises cannot contribute anything externally. A tenant gives them the same
intelligence loop entirely on their own data: private failure fingerprints, private
advisories, and recommendations derived only from their local CodeTrials history. No
network is required and nothing leaves the machine.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from codetrials.intelligence.advisories import build_advisories, seed_advisories
from codetrials.intelligence.fingerprints import FailureFingerprint, build_fingerprints
from codetrials.intelligence.ingestion import IntelligenceStore
from codetrials.intelligence.packs import build_packs, pack_id_for


@dataclass(frozen=True, slots=True)
class TenantRecommendation:
    fingerprint_id: str
    pack_id: str
    advisory_id: str
    reason: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class TenantIntelligence:
    local_only: bool
    built_at: str
    fingerprints: tuple[FailureFingerprint, ...]
    advisory_ids: tuple[str, ...]
    recommendations: tuple[TenantRecommendation, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "local_only": self.local_only,
            "built_at": self.built_at,
            "fingerprints": [f.to_dict() for f in self.fingerprints],
            "advisory_ids": list(self.advisory_ids),
            "recommendations": [r.to_dict() for r in self.recommendations],
        }


def tenant_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "tenant"


def _store_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "ingest.db"


def build_tenant(
    repo_root: Path, *, local_only: bool = True, min_observations: int = 3,
) -> TenantIntelligence:
    """Build private fingerprints, advisories, and recommendations from local data."""
    store = IntelligenceStore(_store_path(repo_root))
    fingerprints = build_fingerprints(store, min_observations=min_observations)
    advisories = build_advisories(fingerprints)
    seed_ids = {a.id for a in seed_advisories()}
    # Private advisories are those derived locally (not part of the shared seed set).
    private = [a for a in advisories if a.id not in seed_ids]
    packs_by_advisory = {
        advisory_id: pack.pack_id
        for pack in build_packs(advisories)
        for advisory_id in pack.advisory_ids
    }
    recommendations: list[TenantRecommendation] = []
    for fingerprint, advisory in zip(fingerprints, private, strict=False):
        recommendations.append(
            TenantRecommendation(
                fingerprint_id=fingerprint.fingerprint_id,
                pack_id=packs_by_advisory.get(advisory.id, pack_id_for(advisory)),
                advisory_id=advisory.id,
                reason=(f"{fingerprint.observation_count} local observation(s) of "
                        f"{fingerprint.finding_categories[0]}; apply the matching pack."),
            )
        )
    tenant = TenantIntelligence(
        local_only=local_only,
        built_at=datetime.now(UTC).isoformat(),
        fingerprints=tuple(fingerprints),
        advisory_ids=tuple(a.id for a in private),
        recommendations=tuple(recommendations),
    )
    _save(repo_root, tenant)
    return tenant


def _save(repo_root: Path, tenant: TenantIntelligence) -> Path:
    directory = tenant_dir(repo_root)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "tenant.json"
    path.write_text(json.dumps(tenant.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path


def load_tenant(repo_root: Path) -> TenantIntelligence | None:
    path = tenant_dir(repo_root) / "tenant.json"
    if not path.is_file():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    fingerprints: tuple[FailureFingerprint, ...] = ()  # report works off ids; keep light
    recommendations = tuple(
        TenantRecommendation(
            fingerprint_id=str(item["fingerprint_id"]), pack_id=str(item["pack_id"]),
            advisory_id=str(item["advisory_id"]), reason=str(item["reason"]),
        )
        for item in raw.get("recommendations", [])
    )
    return TenantIntelligence(
        local_only=bool(raw.get("local_only", True)),
        built_at=str(raw.get("built_at", "")),
        fingerprints=fingerprints,
        advisory_ids=tuple(raw.get("advisory_ids", [])),
        recommendations=recommendations,
    )


def tenant_report_markdown(tenant: TenantIntelligence) -> str:
    lines = [
        "# Local-only intelligence tenant",
        "",
        f"_Built {tenant.built_at}; local-only: {tenant.local_only}. "
        "No data left this machine._",
        "",
        f"- Private fingerprints: {len(tenant.fingerprints)}",
        f"- Private advisories: {len(tenant.advisory_ids)}",
        f"- Recommendations: {len(tenant.recommendations)}",
        "",
        "## Recommendations",
    ]
    if not tenant.recommendations:
        lines.append("_None yet (need more local observations)._")
    for rec in tenant.recommendations:
        lines.append(f"- {rec.fingerprint_id} -> apply `{rec.pack_id}` ({rec.reason})")
    return "\n".join(lines) + "\n"


def tenant_recommendations(tenant: TenantIntelligence) -> list[TenantRecommendation]:
    return list(tenant.recommendations)
