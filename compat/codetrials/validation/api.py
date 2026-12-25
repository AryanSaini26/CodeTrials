"""Validation Lab HTTP service.

A thin façade over :func:`codetrials.appsec_twin.api.create_appsec_api`, which serves both
the AppSec twin (``/api/appsec-twin/v1/*``) and the validation lab (``/api/validation/v1/*``)
routes from one local app. Re-exported here so callers can import a validation-scoped factory.
Responses carry only categories, hashes, buckets, decisions, and reason codes.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI

from codetrials.appsec_twin.api import create_appsec_api


def create_validation_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Return the combined AppSec twin + validation lab API app."""
    return create_appsec_api(repo_root, token=token)
