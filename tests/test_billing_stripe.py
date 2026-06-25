from __future__ import annotations

import json
from pathlib import Path

from codetrials.billing import (
    BillingStore,
    evaluate_entitlement,
    get_plan,
)


def test_checkout_session_is_test_mode(tmp_path: Path) -> None:
    session = BillingStore(tmp_path).create_checkout_session("team-beta", "local")
    assert session.test_mode
    assert session.url.startswith("https://checkout.stripe.com/")
    assert "test" in session.session_id


def test_portal_url(tmp_path: Path) -> None:
    assert "test" in BillingStore(tmp_path).portal_url("local")


def test_webhook_checkout_completed_activates_subscription(tmp_path: Path) -> None:
    store = BillingStore(tmp_path)
    event = json.loads(
        Path("fixtures/stripe_checkout_completed.json").read_text(encoding="utf-8")
    )
    description = store.apply_webhook_event(event)
    assert "active" in description
    sub = store.get_subscription("local")
    assert sub is not None
    assert sub.status == "active"
    assert sub.plan_id == "team-beta"


def test_webhook_invoice_paid(tmp_path: Path) -> None:
    store = BillingStore(tmp_path)
    event = json.loads(Path("fixtures/stripe_invoice_paid.json").read_text(encoding="utf-8"))
    assert "invoice paid" in store.apply_webhook_event(event)


def test_webhook_subscription_deleted_cancels(tmp_path: Path) -> None:
    store = BillingStore(tmp_path)
    store.apply_webhook_event(
        {"type": "customer.subscription.deleted",
         "data": {"object": {"id": "sub_1", "metadata": {"org_id": "local"}}}}
    )
    sub = store.get_subscription("local")
    assert sub is not None
    assert sub.status == "canceled"


def test_entitlement_never_blocks_by_default() -> None:
    plan = get_plan("free")
    decision = evaluate_entitlement(plan, reports_this_month=100)
    assert decision.level == "hard_limit_block"
    assert decision.allowed is True  # advisory unless enforce=True


def test_entitlement_enforced_blocks() -> None:
    plan = get_plan("free")
    decision = evaluate_entitlement(plan, reports_this_month=100, enforce=True)
    assert decision.allowed is False


def test_entitlement_soft_warning() -> None:
    plan = get_plan("free")  # 5 reports/mo
    decision = evaluate_entitlement(plan, reports_this_month=5)
    assert decision.level in ("soft_limit_warning", "ok")


def test_entitlement_payment_required_on_canceled() -> None:
    plan = get_plan("team-beta")
    decision = evaluate_entitlement(plan, 0, subscription_status="canceled")
    assert decision.level == "payment_required"
