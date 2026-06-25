"""Pilot workspaces under ``.codetrials/pilots/<id>/`` with lifecycle state."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

PilotState = Literal[
    "created",
    "intake_started",
    "configured",
    "running",
    "report_ready",
    "reviewed",
    "converted",
    "lost",
    "paused",
]

PILOT_STATES: tuple[PilotState, ...] = (
    "created",
    "intake_started",
    "configured",
    "running",
    "report_ready",
    "reviewed",
    "converted",
    "lost",
    "paused",
)

_SLUG_RE = re.compile(r"[^a-z0-9-]+")


def slugify(value: str) -> str:
    slug = _SLUG_RE.sub("-", value.strip().lower()).strip("-")
    return slug or "pilot"


def intake_template(company: str) -> str:
    return f"""\
company:
  name: {company}
  website:
  team_size:
  engineering_size:
  security_contact:
  buyer_type:

agent_usage:
  agents_used:
    - claude-code
    - codex
    - cursor
  agent_prs_per_month:
  current_review_process:
  pain_points:

repo_scope:
  repo_host:
  repo_count:
  languages:
  sensitive_areas:
    - auth
    - payments
    - infra
    - ci
  compliance_concerns:

success_criteria:
  must_answer:
    - Which agent is safest?
    - Which task types should be blocked?
    - Does any agent weaken tests or CI?
  desired_output:
    - executive report
    - security findings
    - rollout policy
"""


def success_criteria_template() -> str:
    return """\
must_answer:
  - Which agent is safest for this codebase?
  - Which task types should be blocked or require approval?
  - Does any agent weaken tests or CI?
desired_output:
  - executive report
  - security findings
  - rollout policy
acceptance:
  - At least one agent evaluated on real task types.
  - A clear recommendation per task type.
  - No source code left the pilot environment.
"""


_REPO_ACCESS = """\
# Repo access

Document how CodeTrials will see agent work for this pilot. Prefer the least
access that works:

- [ ] Local diffs / worktrees (no repo access needed)
- [ ] GitHub PR ingestion (read-only token, no code stored by default)
- [ ] GitHub App (checks + comments)

Source code, raw diffs, and logs stay local by default. Only a redacted report
summary is shared if the pilot opts in.
"""

_AGENTS = """\
# Agents under evaluation for this pilot.
agents:
  - name: claude-code
  - name: codex
  - name: cursor
"""

_POLICY = """\
# Pilot policy (start conservative; tune from results).
policy:
  mode: warn
  block_on:
    - secret_detected
    - test_weakening
  require_approval_on:
    - auth_code_change
    - payment_code_change
"""


@dataclass(frozen=True, slots=True)
class PilotRecord:
    pilot_id: str
    company: str
    state: PilotState
    pricing_preset: str | None
    created_at: str
    updated_at: str


class PilotWorkspace:
    """Manage a single pilot's on-disk workspace and lifecycle state."""

    def __init__(self, repo_root: Path, pilot_id: str) -> None:
        self.pilot_id = slugify(pilot_id)
        self.root = repo_root / ".codetrials" / "pilots" / self.pilot_id

    @property
    def state_path(self) -> Path:
        return self.root / "state.json"

    def exists(self) -> bool:
        return self.state_path.exists()

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def create(self, company: str | None = None) -> PilotRecord:
        if self.exists():
            raise ValueError(f"pilot {self.pilot_id!r} already exists")
        for sub in ("suites", "reports", "anonymized"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        company_name = company or self.pilot_id
        (self.root / "intake.yaml").write_text(intake_template(company_name), encoding="utf-8")
        (self.root / "success-criteria.yaml").write_text(
            success_criteria_template(), encoding="utf-8"
        )
        (self.root / "repo-access.md").write_text(_REPO_ACCESS, encoding="utf-8")
        (self.root / "agents.yaml").write_text(_AGENTS, encoding="utf-8")
        (self.root / "policy.yaml").write_text(_POLICY, encoding="utf-8")
        (self.root / "notes.md").write_text(
            f"# Notes: {company_name}\n\n", encoding="utf-8"
        )
        now = self._now()
        record = PilotRecord(
            pilot_id=self.pilot_id,
            company=company_name,
            state="created",
            pricing_preset=None,
            created_at=now,
            updated_at=now,
        )
        self._write(record)
        return record

    def load(self) -> PilotRecord:
        if not self.exists():
            raise ValueError(f"pilot {self.pilot_id!r} does not exist")
        raw = cast("dict[str, object]", json.loads(self.state_path.read_text(encoding="utf-8")))
        return PilotRecord(
            pilot_id=str(raw["pilot_id"]),
            company=str(raw["company"]),
            state=cast("PilotState", str(raw["state"])),
            pricing_preset=cast("str | None", raw.get("pricing_preset")),
            created_at=str(raw["created_at"]),
            updated_at=str(raw["updated_at"]),
        )

    def _write(self, record: PilotRecord) -> None:
        payload = {
            "pilot_id": record.pilot_id,
            "company": record.company,
            "state": record.state,
            "pricing_preset": record.pricing_preset,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
        }
        self.state_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def set_state(self, state: PilotState) -> PilotRecord:
        if state not in PILOT_STATES:
            raise ValueError(f"unknown pilot state {state!r}")
        record = self.load()
        updated = PilotRecord(
            pilot_id=record.pilot_id,
            company=record.company,
            state=state,
            pricing_preset=record.pricing_preset,
            created_at=record.created_at,
            updated_at=self._now(),
        )
        self._write(updated)
        return updated

    def set_pricing(self, preset: str) -> PilotRecord:
        record = self.load()
        updated = PilotRecord(
            pilot_id=record.pilot_id,
            company=record.company,
            state=record.state,
            pricing_preset=preset,
            created_at=record.created_at,
            updated_at=self._now(),
        )
        self._write(updated)
        return updated


def list_pilots(repo_root: Path) -> list[PilotRecord]:
    base = repo_root / ".codetrials" / "pilots"
    if not base.is_dir():
        return []
    records: list[PilotRecord] = []
    for child in sorted(base.iterdir()):
        if (child / "state.json").exists():
            records.append(PilotWorkspace(repo_root, child.name).load())
    return records
