# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false, reportAttributeAccessIssue=false
"""Commercial Proof Release: assets, honesty guard, pack, metrics, readiness."""

from __future__ import annotations

from pathlib import Path

from codetrials.commercial import assets, metrics, pilot, pricing, targeting
from codetrials.commercial.pack import commercial_proof_summary, write_commercial_pack
from codetrials.commercial.privacy import (
    assert_commercial_public_asset,
    is_honestly_framed,
)
from codetrials.commercial.readiness import (
    commercial_readiness,
    commercial_readiness_summary,
)
from codetrials.exchange.admission import verify_receipt
from codetrials.exchange.passport import verify_passport
from codetrials.exchange.privacy import check_public_artifact_tree

_REPO = Path(__file__).resolve().parents[1]


def test_positioning_and_ladder() -> None:
    summary = assets.positioning_summary()
    assert "verifies AI coding agents" in str(summary["positioning"])
    assert len(assets.PRODUCT_LADDER) == 3
    assert [p.name for p in assets.PRODUCT_LADDER] == [
        "Assessment", "Continuous Assurance", "Trust Exchange"]


def test_one_pagers_and_demos_render() -> None:
    for render in (
        assets.one_page_overview, assets.agent_vendor_explainer, assets.enterprise_buyer_explainer,
        assets.three_minute_demo_script, assets.ten_minute_demo_script,
    ):
        text = render()
        assert text.strip()
        assert_commercial_public_asset(text, source=f"{render.__name__}.md")


def test_honesty_guard_rejects_fabricated_claims() -> None:
    assert not is_honestly_framed("Our customers include Acme and Globex.")
    assert not is_honestly_framed("We earned $2M in revenue last year.")
    assert not is_honestly_framed("Trusted by leading enterprises.")
    assert not is_honestly_framed("SOC 2 certified and ISO 27001 certified.")
    # Unlabelled money is rejected; a labelled hypothesis is accepted.
    assert not is_honestly_framed("The price is $150,000.")
    assert is_honestly_framed("Annual price hypothesis: a target range of $150,000.")
    # "your customers" must not trip the "our customers" guard.
    assert is_honestly_framed("This helps your customers verify your agent.")


def test_pricing_is_labelled_hypothesis() -> None:
    models = pricing.revenue_models()
    assert "hypothesis" in str(models["disclaimer"]).lower()
    assert len(models["paths_to_one_million"]) == 3
    text = pricing.pricing_markdown()
    assert "$" in text
    assert_commercial_public_asset(text, source="pricing.md")


def test_pilot_scope_is_paid_and_source_free() -> None:
    scope = pilot.pilot_scope()
    assert scope["paid"] is True
    assert scope["name"] == "CodeTrials External Agent Trust Pilot"
    assert_commercial_public_asset(scope, source="pilot.json")
    assert_commercial_public_asset(pilot.pilot_scope_markdown(), source="pilot.md")


def test_targeting_ships_profiles_not_names() -> None:
    plan = targeting.targeting_plan()
    assert len(plan["agent_vendor_profiles"]) == 7
    assert len(plan["buyer_discovery_questions"]) == 10
    template = targeting.target_list_template("vendor", 50)
    assert len(template["slots"]) == 50
    # Every slot ships empty — no fabricated company names.
    assert all(slot["name"] == "" for slot in template["slots"])


def test_metrics_scaffold_ships_empty() -> None:
    scaffold = metrics.metrics_scaffold()
    assert all(value is None for value in scaffold["sales"].values())
    assert all(value is None for value in scaffold["product"].values())
    # Recording a real number fills exactly that metric.
    recorded = metrics.record_metrics({"paid_pilots": 1, "unknown_metric": 99})
    assert recorded["sales"]["paid_pilots"] == 1
    assert recorded["sales"]["qualified_buyer_conversations"] is None


def test_decision_gates_and_trials() -> None:
    gates = metrics.decision_gates()
    assert len(gates["gates"]) == 5
    trials = gates["execution_trials"]
    assert len(trials) == 12
    field_work = [t for t in trials if t["kind"] == "field_work"]
    assert len(field_work) == 4  # trials 9-12 are human field work


def test_commercial_pack_bundles_verifying_samples() -> None:
    summary = commercial_proof_summary()
    assert summary["release"] == "CodeTrials Commercial Proof Release"
    assert verify_passport(summary["sample_assurance_passport"]).passport_status == "valid"
    receipt = summary["sample_admission_receipt"]
    assert isinstance(receipt, dict) and verify_receipt(receipt)
    assert_commercial_public_asset(summary, source="summary.json")


def test_commercial_pack_writes_source_free_tree(tmp_path: Path) -> None:
    out = write_commercial_pack(tmp_path / "pack")
    files = sorted(p.name for p in out.iterdir())
    assert "one-page-overview.md" in files
    assert "commercial-proof-summary.json" in files
    check = check_public_artifact_tree(out, label="test_commercial_pack")
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def test_readiness_reports_pass() -> None:
    checks = commercial_readiness(_REPO)
    summary = commercial_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    # Field work (vendor/buyer calls, pilot) is honestly reported as warnings, never faked.
    assert summary["warn"] >= 4
