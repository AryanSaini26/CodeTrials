"""Source-free discovery question generation for Launch Kit workflows."""

from __future__ import annotations

from pathlib import Path

from codetrials.launch.personas import PERSONA_ORDER, PersonaId, get_persona, list_personas

QUESTION_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("current AI coding agent usage", "How are AI coding agents used today, and by which teams?"),
    ("GitHub and PR workflow", "Where do agent-created changes enter GitHub and PR review?"),
    ("MCP and tool access", "Which tools, MCP servers, or wrappers can agents call?"),
    ("CI and secrets access", "Which CI jobs, secrets, or credentials can agent workflows reach?"),
    ("security review process", "How are risky agent changes reviewed and blocked today?"),
    ("governance process", "Who defines policy for safe AI coding-agent adoption?"),
    ("incident concerns", "What agent failure or data-flow incident would be most concerning?"),
    ("budget and urgency", "What timeline or budget bucket would make an assessment worthwhile?"),
    ("pilot blockers", "What blockers would prevent a small source-free pilot from starting?"),
    ("success criteria", "What evidence would prove the pilot was useful?"),
)


def discovery_questions(persona_id: str) -> str:
    persona = get_persona(persona_id)
    lines = [
        f"# Discovery Questions: {persona.title}",
        "",
        "Source-free guidance: do not request names, emails, company names, repository URLs, "
        "source code, prompts, raw logs, diffs, secrets, or private buyer data.",
        "",
        "These questions are neutral discovery prompts. They avoid manipulative claims and focus "
        "on fit, evidence, constraints, and buyer-owned next steps.",
        "",
        f"Persona id: `{persona.id}`",
        "",
        "## Persona-specific questions",
        "",
    ]
    lines.extend(f"- {question}" for question in persona.qualifying_questions)
    lines.extend(["", "## Category questions", ""])
    for category, question in _persona_category_questions(persona.id):
        lines.extend([f"### {category}", "", f"- {question}", ""])
    return "\n".join(lines).rstrip() + "\n"


def _persona_category_questions(persona_id: PersonaId) -> list[tuple[str, str]]:
    persona_prefix = {
        "appsec": "For AppSec review, ",
        "platform_lead": "For platform rollout, ",
        "developer_productivity": "For developer productivity, ",
        "ai_governance": "For AI governance, ",
        "security_engineering_manager": "For security engineering operations, ",
        "startup_cto": "For a lean startup pilot, ",
        "vp_engineering": "For engineering leadership, ",
        "ciso": "For security leadership, ",
    }[persona_id]
    return [
        (category, persona_prefix + question[0].lower() + question[1:])
        for category, question in QUESTION_CATEGORIES
    ]


def discovery_guide() -> str:
    lines = [
        "# CodeTrials Launch Discovery Guide",
        "",
        "Use this guide to run a source-free buyer discovery conversation. Do not collect names, "
        "emails, company names, repository URLs, source code, prompts, logs, diffs, secrets, or "
        "private buyer data.",
        "",
        "## Personas",
        "",
    ]
    for persona in list_personas():
        lines.append(f"- `{persona.id}` — {persona.title}: {persona.preferred_demo_angle}")
    lines.extend(["", "## Core question categories", ""])
    for category, question in QUESTION_CATEGORIES:
        lines.append(f"- {category}: {question}")
    lines.extend(["", "## Persona files", ""])
    for persona_id in PERSONA_ORDER:
        lines.append(f"- Run `codetrials launch discovery questions --persona {persona_id}`.")
    return "\n".join(lines) + "\n"


def write_questions(path: Path, persona_id: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(discovery_questions(persona_id), encoding="utf-8")
    return path


def write_guide(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(discovery_guide(), encoding="utf-8")
    return path
