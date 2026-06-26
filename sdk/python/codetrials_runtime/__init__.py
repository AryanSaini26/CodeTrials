"""CodeTrials Runtime SDK (Python).

Preflight agent actions against a local runtime proxy (in-process) or a remote
Runtime API. The in-process client needs a repo root; the remote client needs a
base URL.

    from codetrials_runtime import CodeTrialsRuntime

    runtime = CodeTrialsRuntime(repo_root=".", session_id="...")
    decision = runtime.preflight({"kind": "file_write", "path": "src/auth/session.py"})
    if decision.allow:
        ...
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import cast


@dataclass(frozen=True, slots=True)
class Decision:
    decision: str
    reason_code: str
    allowed: bool
    enforced: bool

    @property
    def allow(self) -> bool:
        return self.allowed

    @property
    def blocked(self) -> bool:
        return self.decision == "block" and self.enforced


class CodeTrialsRuntime:
    """Client for runtime preflight/action/result decisions."""

    def __init__(
        self,
        *,
        session_id: str,
        repo_root: str | Path | None = None,
        base_url: str | None = None,
        token: str | None = None,
        mode: str = "enforce",
    ) -> None:
        if repo_root is None and base_url is None:
            raise ValueError("provide repo_root (in-process) or base_url (remote)")
        self.session_id = session_id
        self.repo_root = Path(repo_root) if repo_root is not None else None
        self.base_url = base_url.rstrip("/") if base_url else None
        self.token = token
        self.mode = mode

    def preflight(self, source: dict[str, object]) -> Decision:
        if self.base_url is not None:
            return self._remote_preflight(source)
        return self._local_preflight(source)

    def action(self, source: dict[str, object]) -> Decision:
        """Alias for preflight (propose an action and get a decision)."""
        return self.preflight(source)

    def result(self, action_id: str, status: str) -> bool:
        if self.base_url is None:
            return True  # in-process results are recorded by the proxy already
        body = {"session_id": self.session_id, "action_id": action_id, "status": status}
        response = self._post("/api/runtime/actions/result", body)
        return bool(response.get("recorded", False))

    def _local_preflight(self, source: dict[str, object]) -> Decision:
        from codetrials.runtime.proxy import ProxyMode, RuntimeProxy

        assert self.repo_root is not None
        proxy = RuntimeProxy(self.repo_root, mode=cast("ProxyMode", self.mode))
        outcome = proxy.preflight(self.session_id, source)
        return Decision(
            decision=outcome.decision,
            reason_code=outcome.reason_code,
            allowed=outcome.allowed,
            enforced=outcome.enforced,
        )

    def _remote_preflight(self, source: dict[str, object]) -> Decision:
        body = {"session_id": self.session_id, "source": source, "mode": self.mode}
        data = self._post("/api/runtime/actions/preflight", body)
        return Decision(
            decision=str(data["decision"]),
            reason_code=str(data["reason_code"]),
            allowed=bool(data["allowed"]),
            enforced=bool(data["enforced"]),
        )

    def _post(self, path: str, body: dict[str, object]) -> dict[str, object]:
        assert self.base_url is not None
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            return cast("dict[str, object]", json.loads(response.read().decode("utf-8")))


__all__ = ["CodeTrialsRuntime", "Decision"]
