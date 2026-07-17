"""CodeTrials Agent Trust Exchange SDK (Python).

Reads the exchange decision vocabulary, runs the bundled north-star demo and adversarial attack
suite, and independently verifies Decision Receipts, action permits, trust bundles, and cross-org
assurance proofs — through either local helpers (``repo_root``) or the ``/api/exchange/v1/*`` API
(``base_url``). Responses carry hashes, buckets, categories, reason codes, and signatures only —
never source, names, URLs, secrets, or raw credentials. No operation issues a real credential, makes
a live external call, or changes a customer system.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class ExchangeSDKError(RuntimeError):
    """Raised when an Exchange SDK operation cannot complete safely."""


class ExchangeClient:
    """Thin client for the CodeTrials Agent Trust Exchange."""

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        base_url: str | None = None,
        token: str | None = None,
    ) -> None:
        if repo_root is None and base_url is None:
            repo_root = "."
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else None
        self.base_url = base_url.rstrip("/") if base_url else None
        self.token = token

    def _url(self, path: str) -> str:
        if self.base_url is None:
            raise ExchangeSDKError("base_url is required for remote Exchange API calls")
        return f"{self.base_url}{path}"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(self, path: str, method: str, body: object | None = None) -> dict[str, object]:
        data = json.dumps(body if body is not None else {}).encode("utf-8") if (
            method == "POST") else None
        request = urllib.request.Request(self._url(path), data=data, method=method)
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            payload: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ExchangeSDKError(f"{method} {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def call(self, path: str, method: str, body: object | None = None) -> dict[str, object]:
        """Public HTTP call helper (used by the v2 client views)."""
        return self._request(path, method, body)

    def reasons(self) -> dict[str, object]:
        """Return admission decisions and reason codes."""
        if self.base_url:
            return self._request("/api/exchange/v1/reasons", "GET")
        from codetrials.exchange.reasons import ADMISSION_DECISIONS, EXCHANGE_REASON_CODES

        return {
            "admission_decisions": list(ADMISSION_DECISIONS),
            "reason_codes": [code.to_dict() for code in EXCHANGE_REASON_CODES],
        }

    def demo(self) -> dict[str, object]:
        """Run the bundled source-free north-star admission demo."""
        if self.base_url:
            return self._request("/api/exchange/v1/demo", "GET")
        from codetrials.exchange.demo import build_demo_fixture

        return build_demo_fixture()

    def attack_suite(self) -> dict[str, object]:
        """Run the adversarial attack suite; every case must be blocked."""
        if self.base_url:
            return self._request("/api/exchange/v1/attack-suite", "GET")
        from codetrials.exchange.demo import attack_suite_report

        return attack_suite_report()

    def verify(self, artifact: dict[str, object]) -> dict[str, object]:
        """Independently verify a receipt, permit, trust bundle, or assurance proof."""
        if self.base_url:
            return self._request("/api/exchange/v1/verify", "POST", artifact)
        return _verify_local(artifact)


def _verify_local(artifact: dict[str, object]) -> dict[str, object]:
    from codetrials.exchange.admission import verify_receipt
    from codetrials.exchange.federation import (
        is_exchange_proof,
        verify_assurance_proof,
        verify_trust_bundle,
    )
    from codetrials.exchange.permits import verify_permit
    from codetrials.exchange.privacy import find_raw_exchange_keys

    if find_raw_exchange_keys(artifact):
        raise ExchangeSDKError("artifact contains raw/private keys")
    # A north-star demo fixture is verified through its embedded Decision Receipt.
    decision = artifact.get("admission_decision")
    if isinstance(decision, dict):
        receipt = cast("dict[str, object]", decision).get("receipt")
        if isinstance(receipt, dict):
            artifact = cast("dict[str, object]", receipt)
    artifact_type, ok = "unknown", False
    if "request_hash" in artifact and "decision" in artifact:
        artifact_type, ok = "decision_receipt", verify_receipt(artifact)
    elif "permit_id" in artifact:
        artifact_type = "action_permit"
        ok = verify_permit(
            artifact, capability=str(artifact.get("capability_category", "")),
            surface=str(artifact.get("protected_surface", "")),
            audience_hash=str(artifact.get("audience_hash", "")),
            now="0000-01-01T00:00:00Z").permit_status in ("valid", "expired", "spent")
    elif is_exchange_proof(artifact):
        if "trust_bundle_hash" in artifact:
            artifact_type, ok = "trust_bundle", verify_trust_bundle(artifact)
        else:
            artifact_type = "assurance_proof"
            ok = verify_assurance_proof(
                artifact, trust_bundle=None,
                relying_audience=str(artifact.get("relying_audience", ""))).proof_status != (
                    "tampered")
    return {
        "artifact_type": artifact_type,
        "signature_ok": ok,
        "reason_code": "EXCHANGE_PASSPORT_VALID" if ok else "EXCHANGE_PASSPORT_TAMPERED",
    }


__all__ = ["ExchangeClient", "ExchangeSDKError"]


class ExchangeV2Client:
    """Client for the public-key ``/api/exchange/v2/*`` surface (local or HTTP).

    Exposes the v4.3 issuer, passport, receipt, admission, pilot, and metrics operations. Local mode
    uses the in-process services; HTTP mode calls the API. Responses are source-free.
    """

    def __init__(
        self, *, repo_root: str | Path | None = None, base_url: str | None = None,
        token: str | None = None,
    ) -> None:
        self._inner = ExchangeClient(repo_root=repo_root, base_url=base_url, token=token)

    def issuer(self) -> dict[str, object]:
        if self._inner.base_url:
            return self._inner.call("/api/exchange/v2/issuer", "GET")
        from codetrials.exchange.bilateral import build_vendor

        return build_vendor().public_metadata()

    def verify_passport(
        self, envelope: dict[str, object], public_key_hex: str) -> dict[str, object]:
        if self._inner.base_url:
            return self._inner.call(
                "/api/exchange/v2/passports/verify", "POST",
                {"envelope": envelope, "public_key_hex": public_key_hex})
        from codetrials.exchange import passport_v2
        from codetrials.exchange.signing import verifier_from_public_hex

        verifier = verifier_from_public_hex(public_key_hex)
        return passport_v2.verify_passport(envelope, verifier).to_public_dict()

    def verify_receipt(self, envelope: dict[str, object], public_key_hex: str) -> dict[str, object]:
        if self._inner.base_url:
            return self._inner.call(
                "/api/exchange/v2/receipts/verify", "POST",
                {"envelope": envelope, "public_key_hex": public_key_hex})
        from codetrials.exchange import receipts_v2
        from codetrials.exchange.signing import verifier_from_public_hex

        result = receipts_v2.verify_receipt(envelope, verifier_from_public_hex(public_key_hex))
        return {"ok": result.ok, "decision": result.decision}

    def evaluate_admission(self) -> dict[str, object]:
        if self._inner.base_url:
            return self._inner.call("/api/exchange/v2/admission/evaluate", "POST", {})
        from codetrials.exchange.bilateral import run_bilateral_demo

        return run_bilateral_demo()

    def pilot_status(self) -> dict[str, object]:
        if self._inner.base_url:
            return self._inner.call("/api/exchange/v2/pilot/status", "GET")
        from codetrials.exchange.pilot_appliance import run_once

        return run_once()

    def metrics(self) -> dict[str, object]:
        if self._inner.base_url:
            return self._inner.call("/api/exchange/v2/metrics", "GET")
        from codetrials.exchange.pilot_appliance import pilot_metrics_scaffold

        return pilot_metrics_scaffold()


# Named v2 clients (thin views over ExchangeV2Client) for the documented SDK surface.
class IssuerClient(ExchangeV2Client):
    def get(self) -> dict[str, object]:
        return self.issuer()


class PassportClient(ExchangeV2Client):
    def verify(self, envelope: dict[str, object], public_key_hex: str) -> dict[str, object]:
        return self.verify_passport(envelope, public_key_hex)


class ReceiptClient(ExchangeV2Client):
    def verify(self, envelope: dict[str, object], public_key_hex: str) -> dict[str, object]:
        return self.verify_receipt(envelope, public_key_hex)


class AdmissionClient(ExchangeV2Client):
    def evaluate(self) -> dict[str, object]:
        return self.evaluate_admission()


class PilotClient(ExchangeV2Client):
    def status(self) -> dict[str, object]:
        return self.pilot_status()


__all__ += [
    "AdmissionClient", "ExchangeV2Client", "IssuerClient", "PassportClient", "PilotClient",
    "ReceiptClient",
]
