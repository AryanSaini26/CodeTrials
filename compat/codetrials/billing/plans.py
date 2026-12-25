"""Plan and entitlement definitions (beta packaging — not enforced)."""

from __future__ import annotations

from dataclasses import dataclass

# A negative limit means "unlimited".
UNLIMITED = -1


@dataclass(frozen=True, slots=True)
class Plan:
    name: str
    description: str
    reports_per_month: int
    projects: int
    users: int
    cloud_upload: bool
    github_app: bool
    self_hosted: bool


PLANS: dict[str, Plan] = {
    "free": Plan(
        "free", "Local engine + limited cloud uploads.",
        reports_per_month=5, projects=1, users=1,
        cloud_upload=True, github_app=False, self_hosted=True,
    ),
    "private-report": Plan(
        "private-report", "A delivered private benchmark report.",
        reports_per_month=20, projects=3, users=5,
        cloud_upload=True, github_app=False, self_hosted=True,
    ),
    "team-beta": Plan(
        "team-beta", "Hosted team beta with the GitHub App.",
        reports_per_month=100, projects=10, users=10,
        cloud_upload=True, github_app=True, self_hosted=True,
    ),
    "self-hosted-beta": Plan(
        "self-hosted-beta", "Self-hosted with a runner and unlimited local reports.",
        reports_per_month=UNLIMITED, projects=UNLIMITED, users=UNLIMITED,
        cloud_upload=True, github_app=True, self_hosted=True,
    ),
    "enterprise": Plan(
        "enterprise", "Everything, custom.",
        reports_per_month=UNLIMITED, projects=UNLIMITED, users=UNLIMITED,
        cloud_upload=True, github_app=True, self_hosted=True,
    ),
}


def plan_names() -> tuple[str, ...]:
    return tuple(PLANS)


def get_plan(name: str) -> Plan:
    try:
        return PLANS[name]
    except KeyError as error:
        raise ValueError(
            f"unknown plan {name!r}; choose one of: {', '.join(PLANS)}"
        ) from error


def has_feature(plan: Plan, feature: str) -> bool:
    """Return whether a plan entitles a boolean feature."""
    return bool(getattr(plan, feature, False))


def within_limit(plan: Plan, limit_name: str, current: int) -> bool:
    """Return whether ``current`` usage is within the plan's limit."""
    limit = getattr(plan, limit_name, UNLIMITED)
    if not isinstance(limit, int) or limit == UNLIMITED:
        return True
    return current <= limit
