"""Full pilot lifecycle: workspace, pricing, documents, and reports."""

from codetrials.pilot.documents import (
    invoice_draft_markdown,
    proposal_markdown,
    renewal_plan_markdown,
)
from codetrials.pilot.pricing import (
    PRICING_PRESETS,
    PricingPreset,
    get_pricing_preset,
    pricing_preset_names,
)
from codetrials.pilot.report import build_pilot_report, render_pilot_html
from codetrials.pilot.workspace import (
    PILOT_STATES,
    PilotState,
    PilotWorkspace,
    intake_template,
    success_criteria_template,
)

__all__ = [
    "PILOT_STATES",
    "PRICING_PRESETS",
    "PilotState",
    "PilotWorkspace",
    "PricingPreset",
    "build_pilot_report",
    "get_pricing_preset",
    "intake_template",
    "invoice_draft_markdown",
    "pricing_preset_names",
    "proposal_markdown",
    "render_pilot_html",
    "renewal_plan_markdown",
    "success_criteria_template",
]
