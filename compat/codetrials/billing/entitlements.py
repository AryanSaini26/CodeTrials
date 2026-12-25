"""Soft entitlement checks for hosted features.

Local open-source mode is **never** blocked. These levels only gate hosted/team
features, and even then default to advisory warnings unless a deployment opts in
to hard enforcement.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from codetrials.billing.plans import UNLIMITED, Plan

EntitlementLevel = Literal[
    "ok",
    "soft_limit_warning",
    "hard_limit_block",
    "trial_expired",
    "payment_required",
]


@dataclass(frozen=True, slots=True)
class EntitlementDecision:
    level: EntitlementLevel
    allowed: bool
    reason: str


def evaluate_entitlement(
    plan: Plan,
    reports_this_month: int,
    *,
    subscription_status: str | None = None,
    enforce: bool = False,
    warn_ratio: float = 0.8,
) -> EntitlementDecision:
    """Evaluate a hosted action against plan limits and subscription status.

    ``enforce=False`` (the default) never blocks — it downgrades any block to an
    advisory warning so local/open-source use is unaffected.
    """
    if subscription_status == "canceled":
        return _decide("payment_required", "subscription canceled; payment required", enforce)
    if subscription_status == "past_due":
        return _decide("payment_required", "payment past due", enforce)
    if subscription_status == "trial_expired":
        return _decide("trial_expired", "trial expired", enforce)

    limit = plan.reports_per_month
    if limit == UNLIMITED:
        return EntitlementDecision("ok", True, "within plan limit")
    if reports_this_month > limit:
        return _decide(
            "hard_limit_block",
            f"over plan limit ({reports_this_month}/{limit} reports this month)",
            enforce,
        )
    if reports_this_month >= int(limit * warn_ratio):
        return EntitlementDecision(
            "soft_limit_warning",
            True,
            f"approaching plan limit ({reports_this_month}/{limit} reports this month)",
        )
    return EntitlementDecision("ok", True, f"within plan limit ({reports_this_month}/{limit})")


def _decide(level: EntitlementLevel, reason: str, enforce: bool) -> EntitlementDecision:
    # Block only when a deployment explicitly opts in to enforcement.
    return EntitlementDecision(level, allowed=not enforce, reason=reason)
