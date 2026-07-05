"""Deployment bundle generator (v2.3) — make CodeTrials self-hostable.

Generates Docker Compose and Helm bundles for a local, self-hosted CodeTrials enterprise gateway.
No secrets are hardcoded: ``.env.example`` and ``values.yaml`` use placeholders only. ``validate``
scans generated files for accidental secret material and required files.
"""

from __future__ import annotations

import re
from pathlib import Path

DEPLOY_TARGETS: tuple[str, ...] = ("docker-compose", "helm")

# Patterns that look like real secret material and must never appear in generated deploy files.
_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)sk-[A-Za-z0-9]{16,}"),
    re.compile(r"(?i)ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"(?i)-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
    re.compile(r"(?i)\b(password|secret|token|api[_-]?key)\s*[:=]\s*['\"]?[A-Za-z0-9/+]{12,}"),
)

# Placeholder token used everywhere a real value would eventually go.
_PLACEHOLDER = "REPLACE_ME"


def _compose_files() -> dict[str, str]:
    compose = """# CodeTrials enterprise gateway — local self-hosted deployment.
# No secrets are stored here. Copy .env.example to .env and fill in placeholders.
services:
  gateway:
    image: codetrials/enterprise-gateway:local
    command: ["codetrials", "dashboard", "serve", "--host", "0.0.0.0", "--port", "8080"]
    ports:
      - "8080:8080"
    env_file:
      - .env
    volumes:
      - ./volumes/data:/data
      - ./configs:/configs:ro
    restart: unless-stopped
"""
    env_example = f"""# CodeTrials enterprise gateway environment (example — placeholders only).
# Copy to .env and replace placeholders. Never commit a real .env.
CODETRIALS_AGENTOPS_KEY={_PLACEHOLDER}
CODETRIALS_ENTERPRISE_PRIVACY_MODE=aggregate_only
CODETRIALS_ENTERPRISE_POLICY_PROFILE=github-mcp-ci
# GitHub App credentials are supplied at runtime, never baked into images.
GITHUB_APP_ID={_PLACEHOLDER}
GITHUB_APP_WEBHOOK_SECRET={_PLACEHOLDER}
"""
    readme = """# CodeTrials enterprise gateway — Docker Compose

Local, self-hosted deployment of the CodeTrials Enterprise Agent Security Gateway.

## Quickstart

1. `cp .env.example .env` and replace every `REPLACE_ME` placeholder.
2. `docker compose up -d`
3. Open http://localhost:8080/app/enterprise

## Notes

- No secrets are stored in this bundle; `.env` is git-ignored by convention.
- Data persists under `./volumes/data`. Configs are mounted read-only from `./configs`.
- This is a self-hostable, local-first deployment — not a hosted SaaS.
"""
    configs = """# Mounted read-only into the gateway container at /configs.
# Place enterprise-config.yaml and enterprise-policy.yaml here.
"""
    return {
        "compose.yaml": compose,
        ".env.example": env_example,
        "README.md": readme,
        "configs/README.md": configs,
        "volumes/.gitkeep": "",
    }


def _helm_files() -> dict[str, str]:
    chart = """apiVersion: v2
name: codetrials
description: CodeTrials Enterprise Agent Security Gateway (self-hosted)
type: application
version: 0.1.0
appVersion: "2.3"
"""
    values = f"""# CodeTrials enterprise gateway Helm values (placeholders only — no secrets).
image:
  repository: codetrials/enterprise-gateway
  tag: local
  pullPolicy: IfNotPresent
service:
  type: ClusterIP
  port: 8080
privacyMode: aggregate_only
policyProfile: github-mcp-ci
# Secrets are provided via a pre-existing Kubernetes Secret, never inlined here.
existingSecret: {_PLACEHOLDER}
"""
    deployment = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}-gateway
spec:
  replicas: 1
  selector:
    matchLabels:
      app: {{ .Release.Name }}-gateway
  template:
    metadata:
      labels:
        app: {{ .Release.Name }}-gateway
    spec:
      containers:
        - name: gateway
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - containerPort: {{ .Values.service.port }}
          envFrom:
            - secretRef:
                name: {{ .Values.existingSecret }}
"""
    service = """apiVersion: v1
kind: Service
metadata:
  name: {{ .Release.Name }}-gateway
spec:
  type: {{ .Values.service.type }}
  selector:
    app: {{ .Release.Name }}-gateway
  ports:
    - port: {{ .Values.service.port }}
      targetPort: {{ .Values.service.port }}
"""
    readme = """# CodeTrials enterprise gateway — Helm chart

Self-hosted Helm chart for the CodeTrials Enterprise Agent Security Gateway.

## Install

```bash
kubectl create secret generic codetrials-secret --from-literal=CODETRIALS_AGENTOPS_KEY=...
helm install codetrials ./codetrials --set existingSecret=codetrials-secret
```

## Notes

- No secrets are stored in the chart; supply them via an existing Kubernetes Secret.
- `values.yaml` contains placeholders only. This is a self-hostable deployment, not a SaaS.
"""
    return {
        "Chart.yaml": chart,
        "values.yaml": values,
        "templates/deployment.yaml": deployment,
        "templates/service.yaml": service,
        "README.md": readme,
    }


def bundle_files(target: str) -> dict[str, str]:
    """Return the mapping of relative path -> file content for a deployment target."""
    if target == "docker-compose":
        return _compose_files()
    if target == "helm":
        return _helm_files()
    raise ValueError(f"unknown deploy target: {target} (expected one of {DEPLOY_TARGETS})")


def generate_bundle(target: str, out_dir: Path) -> Path:
    """Write the deployment bundle for ``target`` under ``out_dir`` and return it."""
    files = bundle_files(target)
    out_dir.mkdir(parents=True, exist_ok=True)
    for relative, content in files.items():
        path = out_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return out_dir


def scan_for_secrets(text: str) -> list[str]:
    """Return the names of secret patterns found in ``text`` (placeholders are ignored)."""
    hits: list[str] = []
    for pattern in _SECRET_PATTERNS:
        for match in pattern.finditer(text):
            if _PLACEHOLDER in match.group(0):
                continue
            hits.append(pattern.pattern)
            break
    return hits


def _required_files(target: str) -> tuple[str, ...]:
    if target == "docker-compose":
        return ("compose.yaml", ".env.example", "README.md")
    return ("Chart.yaml", "values.yaml", "README.md", "templates/deployment.yaml")


def detect_target(bundle_dir: Path) -> str | None:
    if (bundle_dir / "compose.yaml").is_file():
        return "docker-compose"
    if (bundle_dir / "Chart.yaml").is_file():
        return "helm"
    return None


def validate_bundle(bundle_dir: Path) -> dict[str, object]:
    """Validate a generated bundle: required files present and no hardcoded secrets."""
    target = detect_target(bundle_dir)
    missing: list[str] = []
    secret_hits: list[str] = []
    if target is None:
        return {"target": "unknown", "valid": False, "missing": ["compose.yaml or Chart.yaml"],
                "secret_hits": []}
    for relative in _required_files(target):
        if not (bundle_dir / relative).is_file():
            missing.append(relative)
    for path in sorted(bundle_dir.rglob("*")):
        if path.is_file():
            hits = scan_for_secrets(path.read_text(encoding="utf-8", errors="ignore"))
            secret_hits.extend(f"{path.name}:{hit}" for hit in hits)
    valid = not missing and not secret_hits
    return {"target": target, "valid": valid, "missing": missing, "secret_hits": secret_hits}
