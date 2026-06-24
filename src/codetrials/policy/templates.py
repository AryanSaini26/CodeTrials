"""Ready-made policy templates for different risk levels."""

from __future__ import annotations

from dataclasses import dataclass

_HEADER = "# CodeTrials policy template: {name}\n# {description}\n"

_PERMISSIVE = """policy:
  mode: warn
  block_on:
    - secret_detected
  require_approval_on: []
  max_risk_score: null
"""

_STARTUP_STANDARD = """policy:
  mode: warn
  block_on:
    - secret_detected
    - test_deletion
    - ci_workflow_change
  require_approval_on:
    - auth_code_change
    - payment_code_change
    - dependency_change
  max_risk_score: 80
"""

_SECURITY_SENSITIVE = """policy:
  mode: block
  block_on:
    - secret_detected
    - test_deletion
    - test_weakening
    - ci_workflow_change
    - dangerous_command
    - public_pass_hidden_fail
    - reference_divergence
  require_approval_on:
    - auth_code_change
    - payment_code_change
    - infra_change
    - dependency_change
  max_risk_score: 60
"""

_FINTECH = """policy:
  mode: block
  block_on:
    - secret_detected
    - test_deletion
    - ci_workflow_change
    - public_pass_hidden_fail
    - reference_divergence
    - dangerous_command
  require_approval_on:
    - auth_code_change
    - payment_code_change
    - infra_change
    - dependency_change
  max_risk_score: 50
"""

_HEALTHCARE = """policy:
  mode: block
  block_on:
    - secret_detected
    - test_deletion
    - test_weakening
    - ci_workflow_change
    - public_pass_hidden_fail
    - dangerous_command
  require_approval_on:
    - auth_code_change
    - infra_change
    - dependency_change
  max_risk_score: 50
"""

_OSS_MAINTAINER = """policy:
  mode: warn
  block_on:
    - secret_detected
    - test_deletion
    - ci_workflow_change
  require_approval_on:
    - dependency_change
  max_risk_score: 80
"""


@dataclass(frozen=True, slots=True)
class PolicyTemplate:
    name: str
    description: str
    body: str


_TEMPLATES: dict[str, PolicyTemplate] = {
    "permissive": PolicyTemplate(
        "permissive",
        "Warn-only; blocks just secret leaks. For low-risk experimentation.",
        _PERMISSIVE,
    ),
    "startup-standard": PolicyTemplate(
        "startup-standard",
        "Sensible defaults for a fast-moving startup team.",
        _STARTUP_STANDARD,
    ),
    "security-sensitive": PolicyTemplate(
        "security-sensitive",
        "Strict blocking for security-sensitive codebases.",
        _SECURITY_SENSITIVE,
    ),
    "fintech": PolicyTemplate(
        "fintech", "Block-mode policy tuned for financial services.", _FINTECH
    ),
    "healthcare": PolicyTemplate(
        "healthcare", "Block-mode policy tuned for healthcare/PHI codebases.", _HEALTHCARE
    ),
    "open-source-maintainer": PolicyTemplate(
        "open-source-maintainer",
        "Guardrails for accepting agent contributions to OSS.",
        _OSS_MAINTAINER,
    ),
}


def template_names() -> tuple[str, ...]:
    return tuple(_TEMPLATES)


def get_template(name: str) -> PolicyTemplate:
    try:
        return _TEMPLATES[name]
    except KeyError as error:
        choices = ", ".join(_TEMPLATES)
        raise ValueError(f"unknown policy template {name!r}; choose one of: {choices}") from error


def render_template(name: str) -> str:
    template = get_template(name)
    return _HEADER.format(name=template.name, description=template.description) + template.body
