"""Honest source-free Launch Kit outreach generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.launch.personas import get_persona, list_personas

FORBIDDEN_OUTREACH_CLAIMS: tuple[str, ...] = (
    "trusted by",
    "customer logos",
    "customers include",
    "market leader",
    "guaranteed",
    "revolutionary",
    "10x",
    "viral",
    "fortune 500",
)


@dataclass(frozen=True, slots=True)
class OutreachEmail:
    """Generated source-free outreach email."""

    persona_id: str
    subject: str
    body: str

    def markdown(self) -> str:
        return f"# Outreach email: {self.persona_id}\n\nSubject: {self.subject}\n\n{self.body}\n"


def generate_email(persona_id: str) -> OutreachEmail:
    """Generate a short, honest, feedback-oriented outreach email."""

    persona = get_persona(persona_id)
    pain = _first_sentence(persona.pain_points[0]).lower()
    demo_angle = _first_sentence(persona.preferred_demo_angle)
    subject = "20-minute feedback on AI coding agent security?"
    body = "\n\n".join(
        (
            "Hi,",
            (
                "I'm building CodeTrials, a local-first way to evaluate AI coding agents without "
                "uploading source code, prompts, logs, diffs, secrets, repository identifiers, or "
                "customer data."
            ),
            (
                f"For {persona.title} teams, I'm trying to learn how people handle this problem: "
                f"{pain}"
            ),
            (
                "Would you be open to a 20-minute feedback call? I'm looking for blunt product "
                "feedback, not a sales pitch. If helpful, I can show a source-free sample flow: "
                f"{demo_angle}"
            ),
            "Thanks,\nAryan",
        )
    )
    email = OutreachEmail(persona_id=persona.id, subject=subject, body=body)
    issues = validate_outreach_text(email.markdown())
    if issues:
        raise ValueError(f"outreach email contains unsupported claim(s): {', '.join(issues)}")
    return email


def generate_all_emails() -> tuple[OutreachEmail, ...]:
    """Generate outreach emails for every Launch persona."""

    return tuple(generate_email(persona.id) for persona in list_personas())


def write_email(out: Path, persona_id: str) -> Path:
    """Write one outreach email as Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate_email(persona_id).markdown(), encoding="utf-8")
    return out


def validate_outreach_text(text: str) -> tuple[str, ...]:
    """Return unsupported marketing/fake-traction phrases in outreach text."""

    lowered = text.lower()
    return tuple(claim for claim in FORBIDDEN_OUTREACH_CLAIMS if claim in lowered)


def _first_sentence(text: str) -> str:
    stripped = text.strip()
    if "." not in stripped:
        return stripped
    return stripped.split(".", 1)[0].strip() + "."
