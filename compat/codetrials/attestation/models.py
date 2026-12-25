"""Shared v4.8 attestation foundation models."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

SCHEMA_VERSION = "4.8"
AttestationProfile = Literal[
    "fixture",
    "software-emulated",
    "local-tpm",
    "aws-nitro",
    "gcp-confidential",
    "azure-confidential",
    "spiffe-workload",
    "nvidia-gpu",
    "composite",
    "production-disabled-by-default",
]


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp."""

    return datetime.now(UTC).isoformat().replace("+00:00", "Z")
