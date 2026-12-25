# pyright: reportUnusedFunction=false, reportUnknownArgumentType=false
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
"""Public-safe incident forensics API routes."""

from __future__ import annotations

import os
import time
from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from codetrials.risk.secrets import scan_and_redact

_RATE_LIMIT = 120
_WINDOW_SECONDS = 60
_PRIVATE_KEYS = {"raw_private_ref"}


class IncidentSignalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    incident_id: str = Field(min_length=1)
    schema_version: str = Field(min_length=1)
    source: str = Field(min_length=1)
    status: str = Field(min_length=1)
    severity: str = Field(min_length=1)
    started_at: str = Field(min_length=1)
    detected_at: str = Field(min_length=1)
    resolved_at: str | None = None
    affected_service_categories: list[str] = Field(default_factory=list)
    signal_categories: list[str] = Field(min_length=1)
    telemetry_buckets: list[str] = Field(default_factory=list)
    public_safe_summary: str = Field(min_length=1)
    raw_private_ref: str | None = None

    @field_validator(
        "affected_service_categories",
        "signal_categories",
        "telemetry_buckets",
    )
    @classmethod
    def _non_empty_items(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("list items must be non-empty strings")
        return [item.strip() for item in value]

    def to_payload(self) -> dict[str, object]:
        return cast("dict[str, object]", self.model_dump())


class ReleaseLinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    release: dict[str, object] | None = None
    releases: list[dict[str, object]] | None = None

    @model_validator(mode="after")
    def _has_release_evidence(self) -> ReleaseLinkRequest:
        if self.release is None and not self.releases:
            raise ValueError("release or releases is required")
        return self

    def records(self) -> tuple[Mapping[str, object], ...]:
        if self.releases:
            return tuple(cast("Mapping[str, object]", record) for record in self.releases)
        assert self.release is not None
        return (cast("Mapping[str, object]", self.release),)


class EmptyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


def register_incident_api(
    app: FastAPI,
    repo_root: Path,
    *,
    token: str | None = None,
) -> None:
    """Register v1 incident-forensics JSON API endpoints on an app."""

    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_INCIDENT_API_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _check_rate(request: Request) -> None:
        client = request.client.host if request.client else "local"
        now = time.monotonic()
        recent = [hit for hit in hits[client] if now - hit < _WINDOW_SECONDS]
        if len(recent) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        recent.append(now)
        hits[client] = recent

    def _signal(incident_id: str):
        from codetrials.incident.store import load_incident_signal

        try:
            return load_incident_signal(root, incident_id)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=404, detail="incident not found") from error

    def _optional(load: Any) -> Any | None:
        try:
            return load()
        except (OSError, ValueError):
            return None

    def _classification(signal: Any) -> Any:
        from codetrials.incident import classify_incident_failure
        from codetrials.incident.store import (
            load_attribution,
            load_failure_classification,
            load_release_linkage,
            save_failure_classification,
        )

        loaded = _optional(lambda: load_failure_classification(root, signal.incident_id))
        if loaded is not None:
            return loaded
        linkage = _optional(lambda: load_release_linkage(root, signal.incident_id))
        attribution = _optional(lambda: load_attribution(root, signal.incident_id))
        classification = classify_incident_failure(
            signal,
            linkage=linkage,
            attribution=attribution,
        )
        save_failure_classification(root, classification)
        return classification

    def _impact(signal: Any, classification: Any | None = None) -> Any:
        from codetrials.incident import build_incident_impact
        from codetrials.incident.store import load_impact, save_impact

        loaded = _optional(lambda: load_impact(root, signal.incident_id))
        if loaded is not None:
            return loaded
        impact = build_incident_impact(signal, classification=classification)
        save_impact(root, impact)
        return impact

    @app.post("/api/incidents/v1/ingest")
    async def ingest_incident(
        payload: IncidentSignalRequest,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.incident import IncidentSignalError, validate_incident_signal
        from codetrials.incident.store import save_incident_signal

        try:
            signal = validate_incident_signal(payload.to_payload())
        except IncidentSignalError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        path = save_incident_signal(root, signal)
        return _json_response({"incident": signal.to_dict(), "artifact": str(path)})

    @app.get("/api/incidents/v1/incidents")
    async def list_incidents(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.incident import load_incident_signal_file
        from codetrials.incident.store import incident_base_dir

        incidents_dir = incident_base_dir(root) / "incidents"
        incidents: list[dict[str, object]] = []
        if incidents_dir.is_dir():
            for path in sorted(incidents_dir.glob("*.json")):
                try:
                    incidents.append(load_incident_signal_file(path).to_dict())
                except ValueError:
                    continue
        return _json_response({"incidents": incidents})

    @app.get("/api/incidents/v1/incidents/{incident_id}")
    async def get_incident(
        incident_id: str,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        return _json_response({"incident": _signal(incident_id).to_dict()})

    @app.post("/api/incidents/v1/incidents/{incident_id}/link-release")
    async def link_release(
        incident_id: str,
        payload: ReleaseLinkRequest,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.incident import link_release_records
        from codetrials.incident.store import save_release_linkage

        signal = _signal(incident_id)
        result = link_release_records(signal, payload.records())
        save_release_linkage(root, result)
        return _json_response(result.to_dict())

    @app.post("/api/incidents/v1/incidents/{incident_id}/timeline")
    async def timeline(
        incident_id: str,
        payload: EmptyRequest,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        del payload
        _check_auth(authorization)
        from codetrials.incident import build_timeline
        from codetrials.incident.store import load_release_linkage, save_incident_timeline

        signal = _signal(incident_id)
        linkage = _optional(lambda: load_release_linkage(root, signal.incident_id))
        result = build_timeline(signal, linked_release=linkage)
        save_incident_timeline(root, result)
        return _json_response(result.to_dict())

    @app.post("/api/incidents/v1/incidents/{incident_id}/causal-graph")
    async def causal_graph(
        incident_id: str,
        payload: EmptyRequest,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        del payload
        _check_auth(authorization)
        from codetrials.incident import build_causal_graph
        from codetrials.incident.store import (
            load_incident_timeline,
            load_release_linkage,
            save_causal_graph,
        )

        signal = _signal(incident_id)
        linkage = _optional(lambda: load_release_linkage(root, signal.incident_id))
        timeline_result = _optional(lambda: load_incident_timeline(root, signal.incident_id))
        result = build_causal_graph(signal, linkage=linkage, timeline=timeline_result)
        save_causal_graph(root, result)
        return _json_response(result.to_dict())

    @app.post("/api/incidents/v1/incidents/{incident_id}/attribution")
    async def attribution(
        incident_id: str,
        payload: EmptyRequest,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        del payload
        _check_auth(authorization)
        from codetrials.incident import build_attribution
        from codetrials.incident.store import load_release_linkage, save_attribution

        signal = _signal(incident_id)
        linkage = _optional(lambda: load_release_linkage(root, signal.incident_id))
        result = build_attribution(signal, linkage)
        save_attribution(root, result)
        return _json_response(result.to_dict())

    @app.post("/api/incidents/v1/incidents/{incident_id}/recovery-plan")
    async def recovery_plan(
        incident_id: str,
        payload: EmptyRequest,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        del payload
        _check_auth(authorization)
        from codetrials.incident import build_recovery_plan
        from codetrials.incident.store import (
            load_attribution,
            load_release_linkage,
            save_recovery_plan,
        )

        signal = _signal(incident_id)
        linkage = _optional(lambda: load_release_linkage(root, signal.incident_id))
        attribution_result = _optional(lambda: load_attribution(root, signal.incident_id))
        classification = _classification(signal)
        impact = _impact(signal, classification)
        plan = build_recovery_plan(
            signal,
            linkage=linkage,
            classification=classification,
            impact=impact,
            attribution=attribution_result,
        )
        save_recovery_plan(root, plan)
        return _json_response(plan.to_dict())

    @app.post("/api/incidents/v1/incidents/{incident_id}/postmortem")
    async def postmortem(
        incident_id: str,
        payload: EmptyRequest,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        del payload
        _check_auth(authorization)
        from codetrials.incident import generate_postmortem
        from codetrials.incident.store import (
            load_attribution,
            load_incident_timeline,
            load_recovery_plan,
            load_recovery_verification,
            save_postmortem,
        )

        signal = _signal(incident_id)
        classification = _classification(signal)
        impact = _impact(signal, classification)
        text = generate_postmortem(
            signal,
            timeline=_optional(lambda: load_incident_timeline(root, signal.incident_id)),
            attribution=_optional(lambda: load_attribution(root, signal.incident_id)),
            classification=classification,
            impact=impact,
            recovery_plan=_optional(lambda: load_recovery_plan(root, signal.incident_id)),
            recovery_verification=_optional(
                lambda: load_recovery_verification(root, signal.incident_id)
            ),
        )
        path = save_postmortem(root, signal.incident_id, text)
        return _json_response({"incident_id": signal.incident_id, "postmortem": text,
                               "artifact": str(path)})

    @app.get("/api/incidents/v1/incidents/{incident_id}/proof")
    async def proof(
        incident_id: str,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.incident import (
            IncidentProofError,
            build_incident_proof,
            save_incident_proof,
            verify_incident_proof,
        )

        try:
            result = build_incident_proof(root, incident_id)
        except IncidentProofError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        save_incident_proof(root, result)
        verification = verify_incident_proof(result, repo_root=root, incident_id=incident_id)
        return _json_response({"verification": verification.to_dict(), "proof": result.to_dict()})

    @app.post("/api/incidents/v1/proofs/{proof_id}/verify")
    async def verify_proof(
        proof_id: str,
        payload: EmptyRequest,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        del payload
        _check_auth(authorization)
        from codetrials.incident import load_incident_proof, verify_incident_proof

        try:
            result = load_incident_proof(root, proof_id)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=404, detail="proof not found") from error
        verification = verify_incident_proof(result)
        return _json_response({
            "proof_id": result.proof_id,
            "verified": verification.valid,
            "verification": verification.to_dict(),
        })

    @app.get("/api/incidents/v1/metrics")
    async def metrics(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.incident.metrics import compute_incident_metrics

        return _json_response(compute_incident_metrics(root).to_dict())


def _json_response(payload: object) -> JSONResponse:
    return JSONResponse(cast("Any", _redact_public(payload)))


def _redact_public(value: object) -> object:
    if isinstance(value, str):
        return scan_and_redact(value, "incident.api").text
    if isinstance(value, Mapping):
        cleaned: dict[str, object] = {}
        for key, item in value.items():
            key_text = str(key)
            if key_text in _PRIVATE_KEYS:
                continue
            cleaned[key_text] = _redact_public(item)
        return cleaned
    if isinstance(value, list):
        return [_redact_public(item) for item in value]
    if isinstance(value, tuple):
        return [_redact_public(item) for item in value]
    return value
