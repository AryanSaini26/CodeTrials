"""Self-hosted Production Pilot Runtime deployment bundles."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from codetrials.risk import scan_and_redact

DeploymentTarget = Literal["docker-compose", "helm"]


@dataclass(frozen=True, slots=True)
class DeployValidation:
    target: str
    valid: bool
    missing: tuple[str, ...]
    findings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "target": self.target,
            "valid": self.valid,
            "missing": list(self.missing),
            "findings": list(self.findings),
        }


DOCKER_FILES: dict[str, str] = {
    "compose.yaml": """\
services:
  codetrials-pilot:
    image: codetrials/pilot-runtime:local
    command: ["codetrials", "pilot", "doctor"]
    env_file:
      - .env.example
    volumes:
      - ./configs:/app/configs:ro
      - ./volumes:/app/.codetrials/pilot
    healthcheck:
      test: ["CMD", "/app/healthcheck.sh"]
      interval: 30s
      timeout: 5s
      retries: 3
    network_mode: "bridge"
""",
    ".env.example": """\
CODETRIALS_PILOT_MODE=observe_only
CODETRIALS_PRIVACY_PROFILE=source-free
CODETRIALS_STORAGE_RAW_SOURCE=forbidden
CODETRIALS_STORAGE_RAW_LOGS=forbidden
CODETRIALS_STORAGE_SECRETS=forbidden
""",
    "README.md": """\
# CodeTrials Production Pilot Runtime — Docker Compose

This bundle is self-hosted and observe-only by default. It stores source-free pilot
artifacts under `volumes/` and mounts editable privacy/config defaults from `configs/`.
No secrets are included; wire credentials through your own secret manager.
""",
    "configs/privacy-policy.yaml": """\
profile: source-free
raw_source: forbidden
raw_diffs: forbidden
raw_prompts: forbidden
raw_logs: forbidden
secrets: forbidden
""",
    "healthcheck.sh": """\
#!/bin/sh
test -f /app/configs/privacy-policy.yaml
""",
}


HELM_FILES: dict[str, str] = {
    "Chart.yaml": """\
apiVersion: v2
name: codetrials-pilot-runtime
description: Source-free CodeTrials Production Pilot Runtime
type: application
version: 0.1.0
appVersion: "2.7"
""",
    "values.yaml": """\
mode: observe_only
privacyProfile: source-free
storage:
  rawSource: forbidden
  rawDiffs: forbidden
  rawPrompts: forbidden
  rawLogs: forbidden
  secrets: forbidden
networkPolicy:
  enabled: false
  placeholder: true
""",
    "templates/deployment.yaml": """\
apiVersion: apps/v1
kind: Deployment
metadata:
  name: codetrials-pilot-runtime
spec:
  replicas: 1
  selector:
    matchLabels:
      app: codetrials-pilot-runtime
  template:
    metadata:
      labels:
        app: codetrials-pilot-runtime
    spec:
      containers:
        - name: runtime
          image: codetrials/pilot-runtime:local
          args: ["pilot", "doctor"]
          env:
            - name: CODETRIALS_PILOT_MODE
              value: observe_only
            - name: CODETRIALS_PRIVACY_PROFILE
              value: source-free
""",
    "templates/network-policy.yaml": """\
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: codetrials-pilot-runtime-placeholder
spec:
  podSelector:
    matchLabels:
      app: codetrials-pilot-runtime
  policyTypes:
    - Ingress
    - Egress
""",
    "README.md": """\
# CodeTrials Production Pilot Runtime — Helm

This chart is observe-only by default and carries source-free privacy defaults. The
NetworkPolicy is a placeholder that operators should harden for their cluster.
No credentials or hardcoded secrets are included.
""",
}


def bundle_files(target: DeploymentTarget) -> dict[str, str]:
    if target == "docker-compose":
        return DOCKER_FILES
    if target == "helm":
        return HELM_FILES
    raise ValueError(f"unknown deployment target: {target}")


def generate_deploy_bundle(target: DeploymentTarget, out: Path) -> DeployValidation:
    for relative, content in bundle_files(target).items():
        path = out / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    if target == "docker-compose":
        (out / "volumes").mkdir(parents=True, exist_ok=True)
    return validate_deploy_bundle(out)


def detect_target(path: Path) -> DeploymentTarget | None:
    if (path / "compose.yaml").is_file():
        return "docker-compose"
    if (path / "Chart.yaml").is_file():
        return "helm"
    return None


def validate_deploy_bundle(path: Path) -> DeployValidation:
    target = detect_target(path)
    if target is None:
        return DeployValidation("unknown", False, ("compose.yaml or Chart.yaml",), ())
    required = tuple(bundle_files(target))
    if target == "docker-compose":
        required = (*required, "volumes")
    missing = tuple(relative for relative in required if not (path / relative).exists())
    security = security_check_deploy_bundle(path)
    valid = not missing and not security.findings
    return DeployValidation(target, valid, missing, security.findings)


def security_check_deploy_bundle(path: Path) -> DeployValidation:
    target = detect_target(path) or "unknown"
    findings: list[str] = []
    if not path.exists():
        return DeployValidation(target, False, (str(path),), ("bundle path missing",))
    bundle_text_parts: list[str] = []
    for file_path in sorted(item for item in path.rglob("*") if item.is_file()):
        relative = str(file_path.relative_to(path))
        text = file_path.read_text(encoding="utf-8")
        bundle_text_parts.append(text.lower())
        if scan_and_redact(text, relative).matches:
            findings.append(f"{relative}: secret-like value")
        lowered = text.lower()
        if any(term in lowered for term in ("raw_source: allowed", "rawlogs: allowed")):
            findings.append(f"{relative}: unsafe raw-data storage default")
    bundle_text = "\n".join(bundle_text_parts)
    if "source-free" not in bundle_text:
        findings.append("bundle: missing source-free privacy default")
    if "observe_only" not in bundle_text:
        findings.append("bundle: missing observe_only default")
    return DeployValidation(target, not findings, (), tuple(findings))
