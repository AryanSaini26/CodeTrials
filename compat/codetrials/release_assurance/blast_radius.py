"""Release blast-radius analyzer.

Estimates how far a release reaches from the collected evidence and service map. All raw counts
are reduced to buckets; sensitive domains are flagged by category. Public-safe: buckets,
categories, and booleans only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

BLAST_BUCKETS: tuple[str, ...] = ("low", "medium", "high")


def _count_bucket(value: int, low: int, high: int) -> str:
    if value <= low:
        return "low"
    if value <= high:
        return "medium"
    return "high"


def _str_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in cast("list[object]", value)]
    return []


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


@dataclass(frozen=True, slots=True)
class BlastRadius:
    files_changed_bucket: str
    lines_changed_bucket: str
    services_touched_count: int
    routes_touched_count: int
    sensitive_domains: tuple[str, ...]
    dependencies_changed: tuple[str, ...]
    database_migration_changed: bool
    ci_changed: bool
    iac_changed: bool
    auth_changed: bool
    payment_changed: bool
    public_api_changed: bool
    feature_flag_present: bool
    rollback_available: bool
    overall: str

    def to_dict(self) -> dict[str, object]:
        return {
            "files_changed_bucket": self.files_changed_bucket,
            "lines_changed_bucket": self.lines_changed_bucket,
            "services_touched_count": self.services_touched_count,
            "routes_touched_count": self.routes_touched_count,
            "sensitive_domains": list(self.sensitive_domains),
            "dependencies_changed": list(self.dependencies_changed),
            "database_migration_changed": self.database_migration_changed,
            "ci_changed": self.ci_changed,
            "iac_changed": self.iac_changed,
            "auth_changed": self.auth_changed,
            "payment_changed": self.payment_changed,
            "public_api_changed": self.public_api_changed,
            "feature_flag_present": self.feature_flag_present,
            "rollback_available": self.rollback_available,
            "overall": self.overall,
        }


def build_blast_radius(header: dict[str, object], service_map: dict[str, object]) -> BlastRadius:
    routes = _str_list(header.get("routes_touched"))
    sensitive = tuple(sorted(set(_str_list(header.get("sensitive_domains")))))
    dependencies = tuple(_str_list(header.get("dependencies_changed")))
    services = cast("list[object]", service_map.get("services", []))
    services_count = len(services)

    auth_changed = "auth" in sensitive or "auth" in routes
    payment_changed = "payments" in sensitive or "payment" in routes or "payments" in routes
    public_api_changed = "public_api" in sensitive or "api" in routes
    feature_flag = header.get("feature_flag")
    flag_present = bool(feature_flag)

    files_bucket = _count_bucket(_int(header.get("files_changed")), 3, 15)
    lines_bucket = _count_bucket(_int(header.get("lines_changed")), 50, 300)

    sensitive_flags = sum(
        1 for flag in (auth_changed, payment_changed, public_api_changed,
                       bool(header.get("database_migration_changed")),
                       bool(header.get("ci_changed")), bool(header.get("iac_changed")))
        if flag)
    high = (sensitive_flags >= 2 or files_bucket == "high" or lines_bucket == "high"
            or (sensitive_flags >= 1 and services_count >= 3))
    medium = sensitive_flags >= 1 or files_bucket == "medium" or lines_bucket == "medium" \
        or bool(dependencies)
    overall = "high" if high else "medium" if medium else "low"

    return BlastRadius(
        files_changed_bucket=files_bucket,
        lines_changed_bucket=lines_bucket,
        services_touched_count=services_count,
        routes_touched_count=len(routes),
        sensitive_domains=sensitive,
        dependencies_changed=dependencies,
        database_migration_changed=bool(header.get("database_migration_changed")),
        ci_changed=bool(header.get("ci_changed")),
        iac_changed=bool(header.get("iac_changed")),
        auth_changed=auth_changed,
        payment_changed=payment_changed,
        public_api_changed=public_api_changed,
        feature_flag_present=flag_present,
        rollback_available=bool(header.get("rollback_available")),
        overall=overall,
    )


def explain_blast_radius(blast: BlastRadius) -> str:
    lines = [
        "# Blast radius",
        "",
        f"Overall: **{blast.overall}**",
        f"- files changed: {blast.files_changed_bucket}",
        f"- lines changed: {blast.lines_changed_bucket}",
        f"- services touched: {blast.services_touched_count}",
        f"- routes touched: {blast.routes_touched_count}",
    ]
    flags = [
        ("auth", blast.auth_changed), ("payment", blast.payment_changed),
        ("public API", blast.public_api_changed),
        ("database migration", blast.database_migration_changed),
        ("CI", blast.ci_changed), ("IaC", blast.iac_changed),
    ]
    touched = [name for name, flag in flags if flag]
    lines.append(f"- sensitive areas: {', '.join(touched) if touched else 'none'}")
    lines.append(f"- feature flag present: {blast.feature_flag_present}")
    lines.append(f"- rollback available: {blast.rollback_available}")
    lines.append("")
    return "\n".join(lines)
