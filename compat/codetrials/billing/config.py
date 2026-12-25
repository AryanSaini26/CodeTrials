"""Current-plan configuration for the billing skeleton (no enforcement)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast


def current_plan_name(repo_root: Path) -> str:
    """Return the configured plan name, defaulting to ``free``."""
    path = repo_root / ".codetrials" / "billing.json"
    if not path.is_file():
        return "free"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return "free"
    if isinstance(raw, dict):
        plan = cast("dict[str, object]", raw).get("plan")
        if isinstance(plan, str) and plan:
            return plan
    return "free"


def set_plan(repo_root: Path, plan: str) -> None:
    path = repo_root / ".codetrials" / "billing.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"plan": plan}, indent=2), encoding="utf-8")
