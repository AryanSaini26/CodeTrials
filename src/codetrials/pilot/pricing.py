"""Configurable pilot pricing presets (hypotheses, not enforced billing)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PricingPreset:
    name: str
    label: str
    amount_usd: int
    cadence: str
    description: str


PRICING_PRESETS: dict[str, PricingPreset] = {
    "free-design-partner": PricingPreset(
        "free-design-partner", "Free design partner", 0, "one-time",
        "No charge in exchange for feedback and a reference.",
    ),
    "paid-private-report-500": PricingPreset(
        "paid-private-report-500", "Private report", 500, "one-time",
        "One delivered private benchmark report.",
    ),
    "paid-private-report-1000": PricingPreset(
        "paid-private-report-1000", "Private report (extended)", 1000, "one-time",
        "Extended private report with more agents and task types.",
    ),
    "paid-private-report-2000": PricingPreset(
        "paid-private-report-2000", "Private report (deep)", 2000, "one-time",
        "Deep private report with security focus and rollout policy.",
    ),
    "team-beta-299-month": PricingPreset(
        "team-beta-299-month", "Team beta", 299, "monthly",
        "Hosted team beta with the GitHub App and recurring reports.",
    ),
    "self-hosted-beta-999-month": PricingPreset(
        "self-hosted-beta-999-month", "Self-hosted beta", 999, "monthly",
        "Self-hosted deployment with a runner and unlimited local reports.",
    ),
    "enterprise-custom": PricingPreset(
        "enterprise-custom", "Enterprise", 0, "custom",
        "Custom scope, security review, and pricing.",
    ),
}


def pricing_preset_names() -> tuple[str, ...]:
    return tuple(PRICING_PRESETS)


def get_pricing_preset(name: str) -> PricingPreset:
    try:
        return PRICING_PRESETS[name]
    except KeyError as error:
        raise ValueError(
            f"unknown pricing preset {name!r}; choose one of: {', '.join(PRICING_PRESETS)}"
        ) from error


def format_price(preset: PricingPreset) -> str:
    if preset.cadence == "custom":
        return "custom"
    if preset.amount_usd == 0:
        return "free"
    suffix = "/mo" if preset.cadence == "monthly" else ""
    return f"${preset.amount_usd:,}{suffix}"
