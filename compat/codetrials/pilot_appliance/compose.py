"""Docker Compose pilot package (Phase 5).

Generates and validates a self-hosted Docker Compose pilot package: a backend service, a frontend
service, a local artifact volume, an isolated internal network, healthcheck placeholders, and an
env-file reference only. No secrets are embedded — the compose file references environment variable
*names* via an ``.env`` file only.
"""

from __future__ import annotations

from typing import cast

import yaml

SCHEMA_VERSION = "1.0"

# Env variable names referenced by the compose file (names only; never values).
COMPOSE_ENV_NAMES: tuple[str, ...] = (
    "CODETRIALS_ARTIFACT_ROOT",
    "CODETRIALS_BACKEND_PORT",
    "CODETRIALS_FRONTEND_PORT",
    "CODETRIALS_SOURCE_FREE_MODE",
)


def generate_compose(*, local: bool = False) -> str:
    """Return a source-free Docker Compose pilot package (no embedded secrets)."""
    suffix = "\n# Local override profile: binds to localhost only.\n" if local else "\n"
    return (
        "# CodeTrials Paid Pilot Appliance — self-hosted Docker Compose (source-free)\n"
        "# No secrets are embedded; values come from the referenced .env file (names only).\n"
        'version: "3.9"\n'
        "services:\n"
        "  backend:\n"
        "    image: codetrials/backend:pilot\n"
        "    env_file:\n"
        "      - .env\n"
        "    environment:\n"
        "      CODETRIALS_SOURCE_FREE_MODE: \"true\"\n"
        "    volumes:\n"
        "      - codetrials-artifacts:/var/lib/codetrials/artifacts\n"
        "    networks:\n"
        "      - codetrials-internal\n"
        "    healthcheck:\n"
        "      test: [\"CMD\", \"codetrials\", \"--help\"]\n"
        "      interval: 30s\n"
        "      timeout: 10s\n"
        "      retries: 3\n"
        "  frontend:\n"
        "    image: codetrials/frontend:pilot\n"
        "    env_file:\n"
        "      - .env\n"
        "    depends_on:\n"
        "      - backend\n"
        "    networks:\n"
        "      - codetrials-internal\n"
        "    healthcheck:\n"
        "      test: [\"CMD\", \"true\"]\n"
        "      interval: 30s\n"
        "      timeout: 10s\n"
        "      retries: 3\n"
        "  # reverse-proxy:  # optional placeholder; bring your own TLS/proxy\n"
        "volumes:\n"
        "  codetrials-artifacts:\n"
        "networks:\n"
        "  codetrials-internal:\n"
        "    internal: true\n"
        f"{suffix}"
    )


def env_template() -> str:
    """Return a source-free ``.env.example`` with env variable names only (no values)."""
    return (
        "# CodeTrials Paid Pilot Appliance — environment template (names only, no secret values)\n"
        "# Fill these in locally; never commit real values.\n"
        "CODETRIALS_ARTIFACT_ROOT=./.codetrials\n"
        "CODETRIALS_BACKEND_PORT=8000\n"
        "CODETRIALS_FRONTEND_PORT=3000\n"
        "CODETRIALS_SOURCE_FREE_MODE=true\n"
        "# GitHub App (names only; provide the private key via a path, not inline):\n"
        "CODETRIALS_GITHUB_APP_ID=\n"
        "CODETRIALS_GITHUB_WEBHOOK_SECRET_ENV=CODETRIALS_GITHUB_WEBHOOK_SECRET\n"
        "CODETRIALS_GITHUB_PRIVATE_KEY_PATH=\n"
        "CODETRIALS_PROOF_SIGNING_KEY_PATH=\n"
    )


def validate_compose(text: str) -> tuple[bool, list[str]]:
    """Validate a compose file: services, a volume, a network, healthchecks, and no secrets."""
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["compose is not a mapping"]
    data = cast("dict[str, object]", raw)

    services = data.get("services")
    if not isinstance(services, dict):
        errors.append("missing services")
    else:
        svc = cast("dict[str, object]", services)
        for required in ("backend", "frontend"):
            if required not in svc:
                errors.append(f"missing {required} service")
        for name, body in svc.items():
            if isinstance(body, dict) and "healthcheck" not in cast("dict[str, object]", body):
                errors.append(f"service {name} missing healthcheck")
    if "volumes" not in data:
        errors.append("missing persistent local artifact volume")
    if "networks" not in data:
        errors.append("missing isolated network")

    lowered = text.lower()
    for banned in ("password:", "secret:", "token:", "api_key", "-----begin ", "ghp_"):
        if banned in lowered:
            errors.append(f"embedded secret-like value rejected: {banned}")
    if "https://" in lowered or "http://" in lowered:
        errors.append("embedded URL rejected")
    return (not errors), errors


def validate_env_template(text: str) -> tuple[bool, list[str]]:
    """Validate an env template: names only, no secret values, no webhook URLs."""
    errors: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, _, value = stripped.partition("=")
        value = value.strip()
        if name.strip().endswith(("_PATH",)):
            if value.startswith(("/", "~")):
                errors.append(f"{name.strip()}: absolute paths are not stored; use a relative path")
            continue
        if value and _looks_secret(name.strip(), value):
            errors.append(f"{name.strip()}: env template must not contain a secret value")
        if "://" in value:
            errors.append(f"{name.strip()}: URLs must not appear in the env template")
    return (not errors), errors


def _looks_secret(name: str, value: str) -> bool:
    upper = name.upper()
    allow = value in ("true", "false") or value.isdigit() or value.startswith(("./", "../"))
    if allow:
        return False
    sensitive = any(tok in upper for tok in ("SECRET", "TOKEN", "KEY", "PASSWORD"))
    # Names ending in _ENV or _PATH reference other env names/paths, not values.
    if upper.endswith(("_ENV", "_PATH")):
        return False
    return sensitive and len(value) >= 8


def explain_compose(text: str) -> str:
    ok, errors = validate_compose(text)
    if ok:
        return (
            "Compose: self-hosted backend + frontend, local artifact volume, isolated internal "
            "network, healthchecks, and an .env reference only. No embedded secrets or URLs.")
    return f"Compose: invalid — {', '.join(errors)}"


def compose_validation_record(text: str) -> dict[str, object]:
    ok, errors = validate_compose(text)
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "valid": ok,
        "errors": errors,
        "env_names_referenced": list(COMPOSE_ENV_NAMES),
        "reason_code": "PILOT_COMPOSE_READY" if ok else "PILOT_COMPOSE_INVALID",
        "limitations": ["compose_is_source_free_no_secrets_or_urls"],
    }


def env_validation_record(text: str) -> dict[str, object]:
    ok, errors = validate_env_template(text)
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "valid": ok,
        "errors": errors,
        "reason_code": "PILOT_ENV_TEMPLATE_READY" if ok else "PILOT_ENV_INVALID",
        "limitations": ["env_template_stores_names_only_never_secret_values"],
    }
