"""Local billing store for Stripe **test mode** — no production enforcement.

This never makes network calls and never stores card data. Checkout sessions are
simulated test-mode references; webhook events are applied from local fixtures so
the subscription lifecycle can be exercised offline.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

_SCHEMA = """
CREATE TABLE IF NOT EXISTS billing_customers (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    provider_customer_id TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS subscriptions (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    plan_id TEXT NOT NULL,
    provider_subscription_id TEXT,
    status TEXT NOT NULL,
    current_period_start TEXT,
    current_period_end TEXT,
    cancel_at_period_end INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS invoices (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    provider_invoice_id TEXT,
    amount_due INTEGER NOT NULL DEFAULT 0,
    amount_paid INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

_PROVIDER = "stripe-test"


@dataclass(frozen=True, slots=True)
class CheckoutSession:
    session_id: str
    url: str
    plan_id: str
    org_id: str
    test_mode: bool


@dataclass(frozen=True, slots=True)
class Subscription:
    id: str
    org_id: str
    plan_id: str
    provider_subscription_id: str | None
    status: str
    current_period_start: str | None
    current_period_end: str | None
    cancel_at_period_end: bool


def _stable_id(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{digest}"


class BillingStore:
    def __init__(self, repo_root: Path) -> None:
        self._path = repo_root / ".codetrials" / "billing.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def create_checkout_session(self, plan_id: str, org_id: str = "local") -> CheckoutSession:
        """Create a simulated Stripe test-mode checkout session."""
        session_id = _stable_id("cs_test", org_id, plan_id, self._now())
        url = f"https://checkout.stripe.com/c/pay/{session_id}#test-mode"
        customer_id = _stable_id("cus_test", org_id)
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO billing_customers "
                "(id, org_id, provider, provider_customer_id, created_at) "
                "VALUES (?,?,?,?,?)",
                (_stable_id("bc", org_id), org_id, _PROVIDER, customer_id, self._now()),
            )
        return CheckoutSession(
            session_id=session_id, url=url, plan_id=plan_id, org_id=org_id, test_mode=True
        )

    def portal_url(self, org_id: str = "local") -> str:
        customer_id = _stable_id("cus_test", org_id)
        return f"https://billing.stripe.com/p/session/test/{customer_id}#test-mode"

    def apply_webhook_event(self, event: dict[str, object]) -> str:
        """Apply a Stripe-like webhook event to local subscription/invoice state.

        Returns a short human description of what changed. Only billing metadata
        is read; no source code, secrets, or card data are stored.
        """
        event_type = str(event.get("type", ""))
        data = cast("dict[str, object]", event.get("data", {}))
        obj = cast("dict[str, object]", data.get("object", {}))
        metadata = cast("dict[str, object]", obj.get("metadata", {}))
        org_id = str(metadata.get("org_id") or obj.get("client_reference_id") or "local")
        plan_id = str(metadata.get("plan_id") or obj.get("plan") or "team-beta")

        if event_type in ("checkout.session.completed", "customer.subscription.created"):
            self._upsert_subscription(
                org_id=org_id,
                plan_id=plan_id,
                provider_subscription_id=str(obj.get("subscription") or obj.get("id") or ""),
                status="active",
            )
            return f"subscription active for {org_id} on {plan_id}"
        if event_type == "customer.subscription.updated":
            status = str(obj.get("status") or "active")
            self._upsert_subscription(
                org_id=org_id,
                plan_id=plan_id,
                provider_subscription_id=str(obj.get("id") or ""),
                status=status,
                cancel_at_period_end=bool(obj.get("cancel_at_period_end")),
            )
            return f"subscription {status} for {org_id}"
        if event_type == "customer.subscription.deleted":
            self._upsert_subscription(
                org_id=org_id, plan_id=plan_id,
                provider_subscription_id=str(obj.get("id") or ""), status="canceled",
            )
            return f"subscription canceled for {org_id}"
        if event_type in ("invoice.paid", "invoice.payment_succeeded"):
            self._record_invoice(org_id, obj, status="paid")
            return f"invoice paid for {org_id}"
        if event_type == "invoice.payment_failed":
            self._record_invoice(org_id, obj, status="payment_failed")
            return f"invoice payment failed for {org_id}"
        return f"ignored event {event_type or '(none)'}"

    def _upsert_subscription(
        self,
        *,
        org_id: str,
        plan_id: str,
        provider_subscription_id: str,
        status: str,
        cancel_at_period_end: bool = False,
    ) -> None:
        sub_id = _stable_id("sub", org_id)
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO subscriptions "
                "(id, org_id, plan_id, provider_subscription_id, status, "
                "current_period_start, current_period_end, cancel_at_period_end) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (
                    sub_id, org_id, plan_id, provider_subscription_id or None, status,
                    self._now(), None, int(cancel_at_period_end),
                ),
            )

    def _record_invoice(self, org_id: str, obj: dict[str, object], *, status: str) -> None:
        invoice_id = _stable_id("inv", org_id, str(obj.get("id") or self._now()))
        amount_due = int(cast("int", obj.get("amount_due", 0)) or 0)
        amount_paid = int(cast("int", obj.get("amount_paid", 0)) or 0)
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO invoices "
                "(id, org_id, provider_invoice_id, amount_due, amount_paid, status, created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (
                    invoice_id, org_id, str(obj.get("id") or ""), amount_due, amount_paid,
                    status, self._now(),
                ),
            )

    def get_subscription(self, org_id: str = "local") -> Subscription | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM subscriptions WHERE org_id=? "
                "ORDER BY current_period_start DESC LIMIT 1",
                (org_id,),
            ).fetchone()
        if row is None:
            return None
        return Subscription(
            id=row["id"],
            org_id=row["org_id"],
            plan_id=row["plan_id"],
            provider_subscription_id=row["provider_subscription_id"],
            status=row["status"],
            current_period_start=row["current_period_start"],
            current_period_end=row["current_period_end"],
            cancel_at_period_end=bool(row["cancel_at_period_end"]),
        )
