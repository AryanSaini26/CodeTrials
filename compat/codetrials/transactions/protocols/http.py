"""Generic HTTP participant request builder and result probe."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class HttpParticipantConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    participant_id: str
    base_url: str
    idempotency_header: str = "Idempotency-Key"
    precondition_header: str = "If-Match"
    compensation_path: str = ""
    probe_path: str
    follow_redirects: bool = False


class PreparedHttpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    method: str
    url: str
    headers: dict[str, str]
    body_digest: str
    follow_redirects: Literal[False] = False


class HttpParticipantAdapter:
    def __init__(self, config: HttpParticipantConfig) -> None:
        if config.follow_redirects:
            raise ValueError("transaction HTTP redirects are disabled")
        if not config.base_url.startswith(("https://", "http://localhost")):
            raise ValueError("participant URL must use HTTPS or localhost")
        self.config = config

    def request(
        self,
        *,
        method: str,
        path: str,
        body: object,
        idempotency_fingerprint: str,
        precondition: str,
    ) -> PreparedHttpRequest:
        return PreparedHttpRequest(
            method=method.upper(),
            url=self.config.base_url.rstrip("/") + "/" + path.lstrip("/"),
            headers={
                self.config.idempotency_header: idempotency_fingerprint,
                self.config.precondition_header: precondition,
                "X-CodeTrials-Request-Digest": hash_obj(body),
            },
            body_digest=hash_obj(body),
            follow_redirects=False,
        )

    def probe_request(self, fingerprint: str) -> PreparedHttpRequest:
        return self.request(
            method="GET",
            path=self.config.probe_path,
            body={},
            idempotency_fingerprint=fingerprint,
            precondition="*",
        )

    def compensation_request(
        self, fingerprint: str, precondition: str
    ) -> PreparedHttpRequest:
        if not self.config.compensation_path:
            raise ValueError("participant declares no compensation endpoint")
        return self.request(
            method="POST",
            path=self.config.compensation_path,
            body={"effect_fingerprint_hash": hash_obj(fingerprint)},
            idempotency_fingerprint="compensate:" + fingerprint,
            precondition=precondition,
        )
