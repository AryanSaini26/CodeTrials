"""Service and ownership mapping.

Maps a release candidate's changed routes, dependencies, and sensitive domains to **service
categories** and **owner categories**. Reuses the AppSec Twin route categories and CODEOWNERS
semantics where available. Public-safe: emits service/owner *categories* and hashed owner
identifiers only — never raw paths, usernames, or emails.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import cast

# Route category -> service category.
_ROUTE_SERVICE: dict[str, str] = {
    "payment": "payments",
    "payments": "payments",
    "auth": "auth",
    "admin": "admin",
    "user_object": "user",
    "api": "public_api",
    "public_api": "public_api",
}

# Sensitive domains worth flagging on a service.
SENSITIVE_DOMAINS: tuple[str, ...] = (
    "payments", "auth", "admin", "public_api", "ci", "iac", "database",
)

# Service category -> default owner category when CODEOWNERS gives nothing.
_OWNER_HINT: dict[str, str] = {
    "payments": "payments-team",
    "auth": "security-team",
    "admin": "platform-team",
    "public_api": "api-team",
    "user": "product-team",
}


@dataclass(frozen=True, slots=True)
class Service:
    category: str
    route_categories: tuple[str, ...]
    sensitive: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "route_categories": list(self.route_categories),
            "sensitive": self.sensitive,
        }


@dataclass(frozen=True, slots=True)
class OwnerEntry:
    service_category: str
    owner_category: str
    owner_hash: str
    confidence: str

    def to_dict(self) -> dict[str, object]:
        return {
            "service_category": self.service_category,
            "owner_category": self.owner_category,
            "owner_hash": self.owner_hash,
            "confidence": self.confidence,
        }


@dataclass(frozen=True, slots=True)
class ServiceMap:
    services: tuple[Service, ...]
    owners: tuple[OwnerEntry, ...]
    dependencies: tuple[str, ...]
    unknown_ownership: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "services": [s.to_dict() for s in self.services],
            "owners": [o.to_dict() for o in self.owners],
            "dependencies": list(self.dependencies),
            "unknown_ownership": self.unknown_ownership,
        }


def _owner_hash(identifier: str) -> str:
    return hashlib.sha256(identifier.encode("utf-8")).hexdigest()[:16]


def _str_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in cast("list[object]", value)]
    return []


def build_service_map(header: dict[str, object]) -> ServiceMap:
    routes = _str_list(header.get("routes_touched"))
    sensitive_domains = set(_str_list(header.get("sensitive_domains")))
    dependencies = _str_list(header.get("dependencies_changed"))

    # Group route categories into service categories.
    by_service: dict[str, set[str]] = {}
    for route in routes:
        service = _ROUTE_SERVICE.get(route, "service")
        by_service.setdefault(service, set()).add(route)
    if not by_service:
        by_service["service"] = set()

    services: list[Service] = []
    owners: list[OwnerEntry] = []
    unknown = False
    for service_category in sorted(by_service):
        route_cats = tuple(sorted(by_service[service_category]))
        sensitive = service_category in sensitive_domains or service_category in (
            "payments", "auth", "admin")
        services.append(Service(service_category, route_cats, sensitive))
        owner_category = _OWNER_HINT.get(service_category)
        if owner_category is None:
            unknown = True
            owners.append(OwnerEntry(service_category, "unknown", "", "unknown"))
        else:
            owners.append(OwnerEntry(
                service_category, owner_category, _owner_hash(owner_category), "medium"))
    return ServiceMap(tuple(services), tuple(owners), tuple(dependencies), unknown)


def explain_service_map(service_map: ServiceMap) -> str:
    lines = ["# Service and ownership map", ""]
    for service in service_map.services:
        flag = " (sensitive)" if service.sensitive else ""
        lines.append(
            f"- service `{service.category}`{flag}: routes "
            f"{', '.join(service.route_categories) or 'none'}")
    lines.append("")
    for owner in service_map.owners:
        lines.append(
            f"- `{owner.service_category}` owned by `{owner.owner_category}` "
            f"(confidence {owner.confidence})")
    if service_map.dependencies:
        lines.append("")
        lines.append(f"Dependencies changed: {', '.join(service_map.dependencies)}")
    if service_map.unknown_ownership:
        lines.append("")
        lines.append("Some services have unknown ownership.")
    lines.append("")
    return "\n".join(lines)
