"""Local/self-hosted ingestion store for privacy-safe aggregate contributions.

The store keeps only aggregate buckets. Every contribution is validated against
the schema and re-checked against the redaction guards before insertion; anything
carrying forbidden fields is rejected. A successful ingest returns a signed receipt
(HMAC-SHA256) the contributor can verify. The store works fully offline — no public
cloud is required.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.intelligence.schema import (
    SCHEMA_VERSION,
    ContributionSchemaError,
    assert_valid,
    contribution_fingerprint,
)

_RECEIPT_KEY_ENV = "CODETRIALS_INTELLIGENCE_KEY"
_DEFAULT_KEY = "codetrials-local-intelligence-key"

# Finding categories that count as security-relevant for the actions table.
_SECURITY_FINDINGS: frozenset[str] = frozenset(
    {"ci_weakening", "test_weakening", "secret_detected", "insecure_code",
     "public_pass_hidden_fail", "ci_workflow_change", "auth_code_change"}
)


class IngestionError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Receipt:
    receipt_id: str
    contribution_id: str
    org_hash: str
    fingerprint: str
    accepted_at: str
    signature: str

    def to_dict(self) -> dict[str, object]:
        return {
            "receipt_id": self.receipt_id,
            "contribution_id": self.contribution_id,
            "org_hash": self.org_hash,
            "fingerprint": self.fingerprint,
            "accepted_at": self.accepted_at,
            "signature": self.signature,
        }


def _key() -> str:
    return os.environ.get(_RECEIPT_KEY_ENV) or _DEFAULT_KEY


def _sign(fields: Mapping[str, object]) -> str:
    payload = {k: v for k, v in fields.items() if k != "signature"}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_receipt(receipt: Receipt) -> bool:
    return hmac.compare_digest(_sign(receipt.to_dict()), receipt.signature)


def org_hash(org_id: str) -> str:
    """A stable, non-reversible identifier so the same org's data can be grouped."""
    return hashlib.sha256(f"codetrials-org:{org_id}".encode()).hexdigest()[:16]


class IntelligenceStore:
    """SQLite-backed store for aggregate contributions, findings, and actions."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS intelligence_contributions (
                    id TEXT PRIMARY KEY,
                    org_hash TEXT NOT NULL,
                    schema_version TEXT NOT NULL,
                    privacy_level TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    language_category TEXT NOT NULL,
                    task_category TEXT NOT NULL,
                    agent_category TEXT NOT NULL,
                    agent_vendor_category TEXT NOT NULL,
                    policy_decision TEXT NOT NULL,
                    risk_score_bucket TEXT NOT NULL,
                    trust_score_bucket TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS intelligence_findings (
                    id TEXT PRIMARY KEY,
                    contribution_id TEXT NOT NULL,
                    finding_category TEXT NOT NULL,
                    severity_bucket TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS intelligence_runtime_actions (
                    id TEXT PRIMARY KEY,
                    contribution_id TEXT NOT NULL,
                    action_category TEXT NOT NULL,
                    decision TEXT NOT NULL
                );
                """
            )

    def ingest(self, payload: Mapping[str, object], *, org_id: str = "local") -> Receipt:
        """Validate, reject-if-forbidden, store, and return a signed receipt."""
        try:
            assert_valid(payload)
        except ContributionSchemaError as error:
            raise IngestionError(f"rejected: {error}") from error
        _assert_no_forbidden(payload)

        contribution_id = str(payload.get("contribution_id") or uuid.uuid4())
        ohash = org_hash(org_id)
        fingerprint = contribution_fingerprint(payload)
        decision = str(payload["policy_decision"])
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO intelligence_contributions
                (id, org_hash, schema_version, privacy_level, source_type,
                 language_category, task_category, agent_category, agent_vendor_category,
                 policy_decision, risk_score_bucket, trust_score_bucket, fingerprint,
                 payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    contribution_id, ohash, str(payload["schema_version"]),
                    str(payload["privacy_level"]), str(payload["source_type"]),
                    str(payload["language_category"]), str(payload["task_category"]),
                    str(payload["agent_category"]), str(payload["agent_vendor_category"]),
                    decision, str(payload["risk_score_bucket"]),
                    str(payload["trust_score_bucket"]), fingerprint,
                    json.dumps(payload, sort_keys=True), str(payload["created_at"]),
                ),
            )
            for category in cast("list[str]", payload.get("finding_categories", [])):
                severity = "high" if category in _SECURITY_FINDINGS else "low"
                conn.execute(
                    "INSERT INTO intelligence_findings VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4()), contribution_id, category, severity),
                )
            for action in cast("list[str]", payload.get("runtime_action_categories", [])):
                conn.execute(
                    "INSERT INTO intelligence_runtime_actions VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4()), contribution_id, action, decision),
                )

        accepted_at = datetime.now(UTC).isoformat()
        fields: dict[str, object] = {
            "receipt_id": str(uuid.uuid4()),
            "contribution_id": contribution_id,
            "org_hash": ohash,
            "fingerprint": fingerprint,
            "accepted_at": accepted_at,
        }
        return Receipt(signature=_sign(fields), **cast("dict[str, str]", fields))

    def ingest_bundle(
        self, bundle: Mapping[str, object], *, org_id: str = "local"
    ) -> list[Receipt]:
        contributions = bundle.get("contributions")
        if not isinstance(contributions, list):
            raise IngestionError("bundle has no 'contributions' list")
        receipts: list[Receipt] = []
        for item in cast("list[object]", contributions):
            if not isinstance(item, dict):
                raise IngestionError("contribution is not an object")
            receipts.append(self.ingest(cast("dict[str, object]", item), org_id=org_id))
        return receipts

    def count(self) -> int:
        with self.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS n FROM intelligence_contributions").fetchone()
        return int(row["n"]) if row else 0

    def get_status(self, contribution_id: str) -> dict[str, object] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, org_hash, fingerprint, created_at FROM intelligence_contributions "
                "WHERE id = ?",
                (contribution_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "contribution_id": row["id"], "org_hash": row["org_hash"],
            "fingerprint": row["fingerprint"], "created_at": row["created_at"],
            "status": "accepted",
        }

    def all_contributions(self) -> list[dict[str, object]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM intelligence_contributions ORDER BY created_at"
            ).fetchall()
        return [cast("dict[str, object]", json.loads(row["payload_json"])) for row in rows]


def _assert_no_forbidden(payload: Mapping[str, object]) -> None:
    from codetrials.cloud.redaction import CloudRedactionError, assert_upload_safe
    from codetrials.telemetry.redaction import TelemetryError, assert_no_forbidden

    try:
        assert_no_forbidden(payload)
        assert_upload_safe(dict(payload))
    except (TelemetryError, CloudRedactionError) as error:
        raise IngestionError(f"rejected (forbidden data): {error}") from error


def current_schema() -> dict[str, object]:
    return {"schema_version": SCHEMA_VERSION, "privacy_level": "anonymous_aggregate"}
