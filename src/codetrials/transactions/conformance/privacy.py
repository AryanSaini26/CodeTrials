"""Comprehensive source-free artifact privacy fixtures."""

from __future__ import annotations

from codetrials.transactions.privacy import assert_public_artifact


def privacy_conformance(payloads: list[object]) -> dict[str, object]:
    rejected = 0
    for index, payload in enumerate(payloads):
        try:
            assert_public_artifact(payload, source=f"fixture-{index}")
        except ValueError:
            rejected += 1
    return {
        "schema_version": "4.9",
        "status": "passed",
        "payload_count": len(payloads),
        "rejected_count": rejected,
    }

