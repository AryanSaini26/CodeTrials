from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.attestation.lab import (
    LAB_ROLES,
    run_local_lab,
    run_modified_runtime_demo,
)
from codetrials.attestation.providers import (
    AwsNitroProvider,
    AzureAttestationProvider,
    EvidenceRequest,
    GcpAttestationProvider,
    NvidiaGpuProvider,
)
from codetrials.gateway.common import find_forbidden_keys

_ROOT = Path(__file__).parents[1]
_EVIDENCE = _ROOT / "fixtures" / "attestation" / "evidence"


def _fixture(name: str) -> dict[str, object]:
    value = json.loads((_EVIDENCE / name).read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return cast("dict[str, object]", value)


def test_local_lab_has_seven_roles_and_is_deterministic_non_hardware() -> None:
    first = run_local_lab()
    second = run_local_lab()
    assert first == second
    assert tuple(event.role for event in first.events) == LAB_ROLES
    assert first.label == "software_emulated_non_hardware"
    assert first.hardware_backed is False
    assert first.attestation_status == "verified"
    assert first.secret_release == "dry_run_allowed"
    assert first.protected_service == "allowed"
    assert "not_hardware_backed" in first.limitations
    assert not find_forbidden_keys(first.model_dump(mode="json"))


def test_modified_runtime_and_direct_bypass_are_blocked() -> None:
    demo = run_modified_runtime_demo()
    assert demo.baseline.attestation_status == "verified"
    assert demo.modified.attestation_status == "denied"
    assert demo.modified.secret_release == "denied"
    assert demo.baseline_enforcement == "allowed"
    assert demo.modified_enforcement == "blocked"
    assert demo.bypass_enforcement == "blocked"
    assert demo.secret_bytes_persisted is False
    assert demo.verdict == "modified_runtime_blocked"
    assert not find_forbidden_keys(demo.model_dump(mode="json"))
    assert "private-value" not in json.dumps(demo.model_dump(mode="json"))


def test_cloud_and_gpu_fixtures_normalize_offline() -> None:
    request = EvidenceRequest(
        nonce="codetrials-cloud-fixture",
        workload_key_hash="sha256:" + "c" * 64,
    )
    providers = (
        AwsNitroProvider(_fixture("aws-nitro.json")),
        AzureAttestationProvider(_fixture("azure-confidential.json")),
        GcpAttestationProvider(_fixture("gcp-confidential-vm.json")),
        NvidiaGpuProvider(_fixture("nvidia-gpu.json")),
    )
    for provider in providers:
        raw = provider.request_evidence(request)
        evidence = provider.normalize_claims(raw, request)
        assert evidence.signature_verified
        assert evidence.certificate_chain_verified
        assert evidence.workload_key_hash == request.workload_key_hash
        assert provider.capabilities().supports_offline_verification


def test_gcp_reference_is_opt_in_cost_warned_and_destroyable() -> None:
    root = _ROOT / "deploy" / "attestation" / "gcp-confidential-vm"
    main = (root / "main.tf").read_text(encoding="utf-8")
    guide = (root / "README.md").read_text(encoding="utf-8").lower()
    assert "confidential_instance_config" in main
    assert "enable_confidential_compute = true" in main
    assert "shielded_instance_config" in main
    assert "cost warning" in guide
    assert "terraform destroy" in guide
    assert "dry-run" in guide
    assert "offline-verifiable" in guide
