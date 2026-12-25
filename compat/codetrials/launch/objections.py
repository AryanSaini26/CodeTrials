"""Objection handling library for Launch Kit workflows."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from codetrials.launch.personas import get_persona

ObjectionId = Literal[
    "data_privacy",
    "source_code_storage",
    "prompt_storage",
    "installation_friction",
    "github_permissions",
    "mcp_security",
    "ci_access",
    "legal_review",
    "budget",
    "build_vs_buy",
    "not_ready_for_agents",
    "already_have_security_tools",
]

OBJECTION_ORDER: tuple[ObjectionId, ...] = (
    "data_privacy",
    "source_code_storage",
    "prompt_storage",
    "installation_friction",
    "github_permissions",
    "mcp_security",
    "ci_access",
    "legal_review",
    "budget",
    "build_vs_buy",
    "not_ready_for_agents",
    "already_have_security_tools",
)

_OVERCLAIMS = (
    "guaranteed",
    "guarantee",
    "zero risk",
    "fully compliant",
    "certified",
    "unbreakable",
    "always secure",
)


@dataclass(frozen=True)
class ObjectionAnswer:
    """One reusable buyer objection response."""

    id: ObjectionId
    title: str
    short_answer: str
    evidence: tuple[str, ...]
    limitations: tuple[str, ...]
    buyer_next_step: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def list_objections() -> tuple[ObjectionAnswer, ...]:
    """Return the objection library in deterministic order."""

    library = _library()
    return tuple(library[objection_id] for objection_id in OBJECTION_ORDER)


def get_objection(objection_id: str) -> ObjectionAnswer:
    """Return one objection answer by id."""

    normalized = objection_id.strip().lower().replace("-", "_")
    library = _library()
    if normalized not in library:
        choices = ", ".join(OBJECTION_ORDER)
        raise ValueError(f"unknown objection {objection_id!r}; choose one of: {choices}")
    return library[normalized]


def validate_objection_library() -> tuple[str, ...]:
    """Validate that the library is complete and avoids overclaims."""

    issues: list[str] = []
    library = list_objections()
    seen = {answer.id for answer in library}
    for expected in OBJECTION_ORDER:
        if expected not in seen:
            issues.append(f"missing objection: {expected}")
    for answer in library:
        text = json.dumps(answer.to_dict()).lower()
        for overclaim in _OVERCLAIMS:
            if overclaim in text:
                issues.append(f"{answer.id} contains overclaim: {overclaim}")
        if not answer.evidence:
            issues.append(f"{answer.id} missing evidence")
        if not answer.limitations:
            issues.append(f"{answer.id} missing limitations")
    return tuple(issues)


def objection_markdown(persona_id: str) -> str:
    """Generate persona-aware objection handling Markdown."""

    persona = get_persona(persona_id)
    lines = [
        f"# Launch Objection Handling: {persona.title}",
        "",
        "Use these as honest, source-free responses. Do not claim compliance certification, "
        "production enforcement, or risk elimination unless separately proven in buyer context.",
        "",
        f"Persona id: `{persona.id}`",
        f"Preferred demo angle: {persona.preferred_demo_angle}",
        "",
    ]
    for answer in list_objections():
        lines.extend(
            [
                f"## {answer.title}",
                "",
                f"Objection id: `{answer.id}`",
                "",
                f"Short answer: {answer.short_answer}",
                "",
                "Evidence to show:",
                "",
            ]
        )
        lines.extend(f"- {item}" for item in answer.evidence)
        lines.extend(["", "Limitations:", ""])
        lines.extend(f"- {item}" for item in answer.limitations)
        lines.extend(["", f"Buyer next step: {answer.buyer_next_step}", ""])
    return "\n".join(lines).rstrip() + "\n"


def write_objection_markdown(path: Path, persona_id: str) -> Path:
    """Write persona-aware objection handling Markdown."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(objection_markdown(persona_id), encoding="utf-8")
    return path


def write_objections_json(path: Path) -> Path:
    """Write the objection library as JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)
    data = [answer.to_dict() for answer in list_objections()]
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _library() -> dict[ObjectionId, ObjectionAnswer]:
    return {
        "data_privacy": ObjectionAnswer(
            id="data_privacy",
            title="Data privacy",
            short_answer=(
                "The Launch Kit is designed around source-free artifacts: bucketed telemetry, "
                "summaries, hashes, reports, and proofs rather than private buyer content."
            ),
            evidence=(
                "Launch scope, intake, discovery, MAP, and success criteria all state source-free "
                "boundaries.",
                "Existing privacy checks reject source, prompts, logs, diffs, secrets, URLs, "
                "emails, names, and customer data in pilot artifacts.",
            ),
            limitations=(
                "The buyer must still review any approved fixture or telemetry export before use.",
                "Local-first artifacts are not a substitute for the buyer's legal privacy review.",
            ),
            buyer_next_step="Review the generated scope and privacy boundary before pilot setup.",
        ),
        "source_code_storage": ObjectionAnswer(
            id="source_code_storage",
            title="Source code storage",
            short_answer=(
                "CodeTrials Launch workflows do not need source code to produce pilot scope."
            ),
            evidence=(
                "Generated Launch artifacts explicitly avoid source code, raw diffs, and "
                "repository URLs.",
                "Reports are built from source-free summaries and fixture categories.",
            ),
            limitations=(
                "Configured evaluation commands in other CodeTrials workflows may inspect a local "
                "worktree when the buyer chooses that mode.",
            ),
            buyer_next_step="Use a source-free pilot profile if source handling is not approved.",
        ),
        "prompt_storage": ObjectionAnswer(
            id="prompt_storage",
            title="Prompt storage",
            short_answer="Launch Kit materials do not ask for raw prompts or completions.",
            evidence=(
                "Discovery, intake, scope, and MAP outputs explicitly forbid raw prompts.",
                "Sensor and pilot privacy policies reject raw prompt/completion fields.",
            ),
            limitations=("A buyer-owned wrapper must enforce this boundary for live telemetry.",),
            buyer_next_step="Confirm prompt/completion fields are excluded from any pilot export.",
        ),
        "installation_friction": ObjectionAnswer(
            id="installation_friction",
            title="Installation friction",
            short_answer=(
                "A pilot can start with fixture-mode or local artifacts before live install."
            ),
            evidence=(
                "Scope profiles include GitHub-only, MCP-security, assessment-lite, and startup "
                "default modes.",
                "MAP timelines separate setup review from telemetry review.",
            ),
            limitations=(
                "Fixture-mode evidence may be less complete than approved live telemetry.",
            ),
            buyer_next_step="Pick the smallest profile that answers the buyer's first decision.",
        ),
        "github_permissions": ObjectionAnswer(
            id="github_permissions",
            title="GitHub permissions",
            short_answer="GitHub permissions can be reviewed before any live installation.",
            evidence=(
                "Pilot GitHub App manifests and permission explainers are generated source-free.",
                "GitHub-only scope can use fixtures when live app installation is premature.",
            ),
            limitations=(
                "Permission review is buyer-specific and should involve the security owner.",
            ),
            buyer_next_step="Review the GitHub-only scope and permission explainer before install.",
        ),
        "mcp_security": ObjectionAnswer(
            id="mcp_security",
            title="MCP security",
            short_answer=(
                "MCP pilots focus on source-free visibility into tools and data-flow risk."
            ),
            evidence=(
                "MCP-security scope excludes raw MCP inputs and outputs.",
                "Gateway-compatible summaries classify tool, permission, credential, and data "
                "labels.",
            ),
            limitations=(
                "Visibility does not equal production enforcement without a later rollout.",
            ),
            buyer_next_step="Start with source-free MCP fixtures and review risky categories.",
        ),
        "ci_access": ObjectionAnswer(
            id="ci_access",
            title="CI access",
            short_answer=(
                "CI can be represented with status and failure categories instead of raw logs."
            ),
            evidence=(
                "Pilot CI telemetry uses source-free status/failure buckets.",
                "Success criteria measure whether CI telemetry is ingested without raw logs.",
            ),
            limitations=("Some CI root-cause details may require buyer-owned follow-up.",),
            buyer_next_step="Confirm which CI statuses are safe to export for the pilot.",
        ),
        "legal_review": ObjectionAnswer(
            id="legal_review",
            title="Legal review",
            short_answer=(
                "Launch artifacts are planning and security-review inputs, not legal advice."
            ),
            evidence=(
                "Generated MAP and scope limitations avoid compliance and legal overclaims.",
                "Privacy boundaries are explicit and reviewable.",
            ),
            limitations=(
                "The buyer's legal team owns contract, privacy, and compliance decisions.",
            ),
            buyer_next_step=(
                "Use the scope, privacy summary, and limitations as legal review inputs."
            ),
        ),
        "budget": ObjectionAnswer(
            id="budget",
            title="Budget",
            short_answer=(
                "The pilot should answer a narrow budget decision before deeper investment."
            ),
            evidence=(
                "Qualification scoring uses bucketed outcomes rather than fake precision.",
                "MAP decision points include continue, pause, paid pilot, paid assessment, or "
                "no-fit.",
            ),
            limitations=(
                "Budget impact depends on buyer scale, workflow risk, and adoption plans.",
            ),
            buyer_next_step="Choose assessment-lite or startup-default when budget is uncertain.",
        ),
        "build_vs_buy": ObjectionAnswer(
            id="build_vs_buy",
            title="Build versus buy",
            short_answer=(
                "CodeTrials can be evaluated as a reference workflow even if the buyer builds."
            ),
            evidence=(
                "Artifacts document architecture, privacy boundaries, proof, and report "
                "expectations.",
                "Source-free outputs can reveal requirements for an internal system.",
            ),
            limitations=("Internal builds may fit better when teams need full custom control.",),
            buyer_next_step=(
                "Use the pilot to compare required controls, time, and maintenance burden."
            ),
        ),
        "not_ready_for_agents": ObjectionAnswer(
            id="not_ready_for_agents",
            title="Not ready for agents",
            short_answer="The Launch Kit can assess readiness before broader agent adoption.",
            evidence=(
                "Personas and discovery prompts include readiness, blockers, and governance gaps.",
                "Assessment-lite does not require broad agent rollout.",
            ),
            limitations=(
                "If no agent use exists, findings may focus on readiness rather than incidents.",
            ),
            buyer_next_step="Run assessment-lite to decide whether to wait or prepare controls.",
        ),
        "already_have_security_tools": ObjectionAnswer(
            id="already_have_security_tools",
            title="Already have security tools",
            short_answer=(
                "CodeTrials complements security tools by focusing on AI agent change evidence."
            ),
            evidence=(
                "Reports emphasize agent workflow, telemetry, proofs, and governance handoffs.",
                "Scope and success criteria can be mapped to existing AppSec or platform "
                "workflows.",
            ),
            limitations=("Existing tools may already cover some findings better than CodeTrials.",),
            buyer_next_step="Identify one agent-specific gap current tools do not answer clearly.",
        ),
    }
