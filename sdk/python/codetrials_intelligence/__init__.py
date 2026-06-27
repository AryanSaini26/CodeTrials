"""CodeTrials Intelligence SDK (Python).

Consume the CodeTrials Intelligence Network from external tools: list and verify
signed advisories and packs, download a pack, submit a privacy-safe aggregate
contribution, and validate a payload's privacy locally before sending.

    from codetrials_intelligence import IntelligenceClient

    client = IntelligenceClient(base_url="http://localhost:8900")
    for advisory in client.list_advisories():
        assert client.verify_advisory(advisory)

Signature verification and privacy validation reuse the local ``codetrials``
package when it is importable; otherwise ``verify_*`` returns ``None`` (unknown).
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from typing import cast


class IntelligenceError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class IntelligenceClient:
    base_url: str
    token: str | None = None

    def _url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}{path}"

    def _get(self, path: str) -> object:
        request = urllib.request.Request(self._url(path), method="GET")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    def _post(self, path: str, payload: dict[str, object]) -> object:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(self._url(path), data=data, method="POST")
        request.add_header("Content-Type", "application/json")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    # --- Advisories -----------------------------------------------------------

    def list_advisories(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/intelligence/v1/advisories"))

    def get_advisory(self, advisory_id: str) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._get(f"/api/intelligence/v1/advisories/{advisory_id}"))

    def verify_advisory(self, advisory: dict[str, object]) -> bool | None:
        """Verify an advisory signature locally (None if codetrials is unavailable)."""
        try:
            from codetrials.intelligence.advisories import advisory_from_dict, verify_advisory
        except ImportError:  # pragma: no cover - external consumers without codetrials
            return None
        return verify_advisory(advisory_from_dict(advisory))

    # --- Packs ----------------------------------------------------------------

    def list_packs(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/intelligence/v1/packs"))

    def get_pack(self, pack_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/intelligence/v1/packs/{pack_id}"))

    def download_pack(self, pack_id: str) -> dict[str, str]:
        """Download a pack's file contents (path -> text)."""
        pack = self.get_pack(pack_id)
        return cast("dict[str, str]", pack.get("contents", {}))

    def verify_pack(self, pack: dict[str, object]) -> bool | None:
        try:
            from codetrials.intelligence.packs import pack_from_dict, verify_pack
        except ImportError:  # pragma: no cover
            return None
        return verify_pack(pack_from_dict(pack))

    # --- Drift / simulate -----------------------------------------------------

    def drift(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/intelligence/v1/drift"))

    def simulate(self, pack_id: str, *, window: str = "90d") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/intelligence/v1/simulate",
                               {"pack_id": pack_id, "window": window}))

    # --- Contribution ---------------------------------------------------------

    def validate_privacy(self, payload: dict[str, object]) -> list[str]:
        """Validate a contribution payload's privacy locally before sending."""
        try:
            from codetrials.intelligence.schema import validate_contribution
        except ImportError:  # pragma: no cover
            raise IntelligenceError("codetrials is required for local privacy validation") from None
        return validate_contribution(payload)

    def submit_contribution(self, payload: dict[str, object]) -> dict[str, object]:
        problems = self.validate_privacy(payload)
        if problems:
            raise IntelligenceError("payload failed privacy validation: " + "; ".join(problems))
        return cast("dict[str, object]",
                    self._post("/api/intelligence/v1/contributions", payload))


__all__ = ["IntelligenceClient", "IntelligenceError"]
