"""Trust internal AI policy template (Phase 11).

Lets teams express a custom internal AI policy that maps requirements to CodeTrials controls. The
template is YAML; validation checks that referenced controls exist. Missing controls are represented
honestly.
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.trust.controls import get_control

SCHEMA_VERSION = "1.0"


def default_template() -> str:
    return (
        "# CodeTrials internal AI policy (customizable).\n"
        'version: "1.0"\n'
        "policy_name: internal-ai-policy\n"
        "requirements:\n"
        "  - id: maintain-agent-inventory\n"
        "    title: Maintain an inventory of AI agents\n"
        "    controls: [agent_inventory_control, agent_owner_control]\n"
        "  - id: enforce-access-policy\n"
        "    title: Enforce agent access policy\n"
        "    controls: [gateway_enforcement_control, credential_scope_control]\n"
        "  - id: require-human-oversight\n"
        "    title: Require human oversight for sensitive actions\n"
        "    controls: [human_approval_control]\n"
        "  - id: monitor-and-test\n"
        "    title: Monitor and red-team validate agents\n"
        "    controls: [adr_monitoring_control, redteam_validation_control]\n")


def validate_template(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["policy is not a mapping"]
    data = cast("dict[str, object]", raw)
    requirements = data.get("requirements")
    if not isinstance(requirements, list) or not requirements:
        return False, ["missing requirements list"]
    for raw_req in cast("list[object]", requirements):
        if not isinstance(raw_req, dict):
            errors.append("requirement is not a mapping")
            continue
        req = cast("dict[str, object]", raw_req)
        if not req.get("id"):
            errors.append("requirement missing id")
        controls = req.get("controls")
        if not isinstance(controls, list) or not controls:
            errors.append(f"requirement {req.get('id')} has no controls")
            continue
        for control in cast("list[object]", controls):
            if get_control(str(control)) is None:
                errors.append(f"requirement {req.get('id')}: unknown control {control}")
    return (not errors), errors


def parse_objectives(text: str) -> list[tuple[str, str, tuple[str, ...]]]:
    """Parse a policy template into (objective_id, title, controls) tuples."""
    raw = yaml.safe_load(text)
    if not isinstance(raw, dict):
        return []
    requirements = cast("dict[str, object]", raw).get("requirements")
    if not isinstance(requirements, list):
        return []
    out: list[tuple[str, str, tuple[str, ...]]] = []
    for raw_req in cast("list[object]", requirements):
        if not isinstance(raw_req, dict):
            continue
        req = cast("dict[str, object]", raw_req)
        controls_raw = req.get("controls", [])
        controls = tuple(
            str(c) for c in cast("list[object]", controls_raw)
            if isinstance(controls_raw, list))
        out.append((str(req.get("id", "requirement")), str(req.get("title", "")), controls))
    return out
