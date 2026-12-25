"""A tiny local session record so ``auth whoami`` has something to show."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.auth.oidc import Identity


def _session_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "auth-session.json"


def save_session(repo_root: Path, identity: Identity, role: str) -> Path:
    path = _session_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "subject": identity.subject,
        "email": identity.email,
        "domain": identity.domain,
        "issuer": identity.issuer,
        "role": role,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_session(repo_root: Path) -> dict[str, str] | None:
    path = _session_path(repo_root)
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return {str(k): str(v) for k, v in raw.items()}


def clear_session(repo_root: Path) -> None:
    _session_path(repo_root).unlink(missing_ok=True)
