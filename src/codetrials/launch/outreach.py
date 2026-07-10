"""Honest source-free Launch Kit outreach generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from codetrials.launch.personas import get_persona, list_personas

FollowupStage = Literal["post-demo", "no-response", "pilot-proposal"]

FOLLOWUP_STAGES: tuple[FollowupStage, ...] = (
    "post-demo",
    "no-response",
    "pilot-proposal",
)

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


@dataclass(frozen=True, slots=True)
class OutreachMessage:
    """Generated source-free outreach message."""

    kind: str
    key: str
    text: str

    def markdown(self) -> str:
        return f"# Outreach {self.kind}: {self.key}\n\n{self.text}\n"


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


def generate_linkedin(persona_id: str) -> OutreachMessage:
    """Generate a concise, honest LinkedIn message."""

    persona = get_persona(persona_id)
    text = (
        f"Hi - I'm building CodeTrials for {persona.title} teams evaluating AI coding agents. "
        "It packages source-free evidence without uploading source, prompts, logs, diffs, or "
        "secrets. Would you be open to a 20-minute feedback call? I'm looking for candid product "
        "feedback, not a pitch."
    )
    message = OutreachMessage(kind="linkedin", key=persona.id, text=text)
    _raise_if_unsupported(message.markdown())
    return message


def generate_all_linkedin() -> tuple[OutreachMessage, ...]:
    """Generate LinkedIn messages for every Launch persona."""

    return tuple(generate_linkedin(persona.id) for persona in list_personas())


def generate_followup(stage: FollowupStage | str) -> OutreachMessage:
    """Generate a concise follow-up message."""

    if stage not in FOLLOWUP_STAGES:
        supported = ", ".join(FOLLOWUP_STAGES)
        raise ValueError(f"unknown follow-up stage: {stage}; supported stages: {supported}")
    text = _followup_text(stage)
    message = OutreachMessage(kind="followup", key=str(stage), text=text)
    _raise_if_unsupported(message.markdown())
    return message


def generate_all_followups() -> tuple[OutreachMessage, ...]:
    """Generate follow-ups for every supported stage."""

    return tuple(generate_followup(stage) for stage in FOLLOWUP_STAGES)


def write_email(out: Path, persona_id: str) -> Path:
    """Write one outreach email as Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate_email(persona_id).markdown(), encoding="utf-8")
    return out


def write_linkedin(out: Path, persona_id: str) -> Path:
    """Write one LinkedIn message as Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate_linkedin(persona_id).markdown(), encoding="utf-8")
    return out


def write_followup(out: Path, stage: FollowupStage | str) -> Path:
    """Write one follow-up message as Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate_followup(stage).markdown(), encoding="utf-8")
    return out


def validate_outreach_text(text: str) -> tuple[str, ...]:
    """Return unsupported marketing/fake-traction phrases in outreach text."""

    lowered = text.lower()
    return tuple(claim for claim in FORBIDDEN_OUTREACH_CLAIMS if claim in lowered)


def _raise_if_unsupported(text: str) -> None:
    issues = validate_outreach_text(text)
    if issues:
        raise ValueError(f"outreach message contains unsupported claim(s): {', '.join(issues)}")


def _followup_text(stage: FollowupStage | str) -> str:
    if stage == "post-demo":
        return (
            "Thanks again for taking a look at the source-free CodeTrials demo. The most useful "
            "feedback would be whether the assessment package, remediation summary, and security "
            "review materials answer the questions your team would actually ask. Would a "
            "20-minute feedback call this week be useful?"
        )
    if stage == "no-response":
        return (
            "Quick follow-up in case this got buried. I'm looking for candid feedback from teams "
            "thinking about AI coding agent security, not a sales pitch. If a 20-minute feedback "
            "call is not useful, no worries."
        )
    if stage == "pilot-proposal":
        return (
            "I drafted a source-free pilot proposal with scope, privacy boundaries, success "
            "criteria, pricing band, and limitations. If it is worth reviewing, could we do a "
            "20-minute feedback call to trim it down to what your team would actually approve?"
        )
    raise ValueError(f"unknown follow-up stage: {stage}")


def _first_sentence(text: str) -> str:
    stripped = text.strip()
    if "." not in stripped:
        return stripped
    return stripped.split(".", 1)[0].strip() + "."
