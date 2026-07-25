"""Comprehensive privacy audit for v4.8 public artifacts."""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.gateway.common import find_forbidden_keys
from codetrials.kernel.secret_broker import contains_secret


class PrivacyAudit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["passed", "failed"]
    forbidden_paths: list[str]
    secret_pattern_detected: bool
    raw_identifier_detected: bool
    checks: list[str]


def audit_attestation_privacy(artifact: object) -> PrivacyAudit:
    forbidden = sorted(set(find_forbidden_keys(artifact)))
    serialized = json.dumps(artifact, sort_keys=True, default=str)
    secret = contains_secret(serialized)
    lowered = serialized.lower()
    raw_identifier = any(
        marker in lowered
        for marker in (
            "repository_url",
            "customer_email",
            "raw_subject",
            "private_key",
            "secret_value",
            "source_code",
        )
    )
    status: Literal["passed", "failed"] = (
        "passed" if not forbidden and not secret and not raw_identifier else "failed"
    )
    return PrivacyAudit(
        status=status,
        forbidden_paths=forbidden,
        secret_pattern_detected=secret,
        raw_identifier_detected=raw_identifier,
        checks=[
            "forbidden_key_scan",
            "secret_pattern_scan",
            "raw_identifier_marker_scan",
            "source_free_serialization",
        ],
    )
