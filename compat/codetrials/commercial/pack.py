"""Commercial Proof Pack — the assembled, source-free go-to-market bundle.

Collects every commercial asset (positioning, one-pagers, explainers, demo scripts, pilot scope,
pricing hypotheses, targeting profiles, metrics scaffold, decision gates) and bundles two *real*
technical samples pulled from the existing v4.2 exchange demo — a sample Assurance Passport and a
sample signed admission receipt — so a buyer can see the actual artifacts, not a mock-up. The whole
pack is honesty- and source-free-checked before it is written to disk.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.commercial import assets, metrics, pilot, pricing, targeting
from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.exchange.privacy import contained_output_path


def commercial_proof_summary() -> dict[str, object]:
    """Return the full Commercial Proof summary, including sample exchange artifacts."""
    from codetrials.exchange.demo import build_demo_fixture

    fixture = build_demo_fixture()
    sample_passport = fixture["passport"]
    sample_receipt = _receipt(fixture)

    summary: dict[str, object] = {
        "schema_version": "1.0",
        "release": "CodeTrials Commercial Proof Release",
        "positioning": assets.positioning_summary(),
        "pilot": pilot.pilot_scope(),
        "pricing": pricing.revenue_models(),
        "targeting": targeting.targeting_plan(),
        "metrics_scaffold": metrics.metrics_scaffold(),
        "decision_gates": metrics.decision_gates(),
        "minimum_sellable_flow": list(assets.minimum_sellable_flow()),
        "sample_assurance_passport": sample_passport,
        "sample_admission_receipt": sample_receipt,
        "success_when": list(pilot.PILOT_SUCCESS_CRITERIA),
        "label": "local_demo",
        "sample": True,
        "privacy": (
            "source-free commercial proof pack; no fabricated customers, logos, testimonials, or "
            "achieved revenue. Money figures are hypotheses. Sample artifacts are source-free."
        ),
    }
    assert_commercial_public_asset(summary, source="commercial-proof-summary.json")
    return summary


def _receipt(fixture: dict[str, object]) -> dict[str, object]:
    decision = fixture.get("admission_decision")
    if isinstance(decision, dict):
        receipt = cast("dict[str, object]", decision).get("receipt")
        if isinstance(receipt, dict):
            return cast("dict[str, object]", receipt)
    return {}


# Markdown assets keyed by output filename.
def _markdown_assets() -> dict[str, str]:
    return {
        "one-page-overview.md": assets.one_page_overview(),
        "agent-vendor-explainer.md": assets.agent_vendor_explainer(),
        "enterprise-buyer-explainer.md": assets.enterprise_buyer_explainer(),
        "three-minute-demo.md": assets.three_minute_demo_script(),
        "ten-minute-demo.md": assets.ten_minute_demo_script(),
        "pilot-scope.md": pilot.pilot_scope_markdown(),
        "pricing.md": pricing.pricing_markdown(),
    }


def _json_assets() -> dict[str, dict[str, object]]:
    return {
        "commercial-proof-summary.json": commercial_proof_summary(),
        "positioning.json": assets.positioning_summary(),
        "pilot-scope.json": pilot.pilot_scope(),
        "revenue-models.json": pricing.revenue_models(),
        "targeting.json": targeting.targeting_plan(),
        "metrics-scaffold.json": metrics.metrics_scaffold(),
        "decision-gates.json": metrics.decision_gates(),
        "target-list-vendors.json": targeting.target_list_template("vendor", 50),
        "target-list-buyers.json": targeting.target_list_template("buyer", 50),
    }


def write_commercial_pack(out_dir: Path) -> Path:
    """Write the full Commercial Proof Pack (honesty- and source-free-checked) under ``out_dir``."""
    root = out_dir.parent if out_dir.name else out_dir
    target = contained_output_path(root, out_dir)
    target.mkdir(parents=True, exist_ok=True)

    for name, text in _markdown_assets().items():
        assert_commercial_public_asset(text, source=name)
        path = contained_output_path(target, target / name)
        path.write_text(text, encoding="utf-8")
    for name, payload in _json_assets().items():
        assert_commercial_public_asset(payload, source=name)
        path = contained_output_path(target, target / name)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target
